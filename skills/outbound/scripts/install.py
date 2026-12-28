"""Check or install missing local software for an explicitly requested full setup."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess as sp
import sys
import tempfile
import time

from setup import private_base

# Stop for review on upstream installer changes. Never pipe a changing response to a shell.
SOURCES = {
    "t3": ("https://t3.codes/install.sh",
           "c2f9ff5bd69fef7e7b8f426e1d2f3b2b33c1ffc3d2e23b45961797132391e8c7"),
    "rakazo": ("https://raw.githubusercontent.com/elie222/rakazo/v0.46.0/infra/compose/install-images.sh",
               "66c3f9a4e29bf275a67d7baa9f2f3c3fc11a4248adfa70fb371f9f84eae53f02"),
}


def run(args, cwd=None, env=None, timeout=20):
    return sp.run(args, stdin=sp.DEVNULL, capture_output=True, check=True, timeout=timeout,
                  cwd=cwd, env=env).stdout.decode(errors="replace").strip()


def clean():
    return {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "LANG", "USER") if k in os.environ}


def install(tool, folder):
    url, digest = SOURCES[tool]
    env = clean()
    env.update(T3CODE_VERSION="0.1.18", RAKAZO_IMAGE_TAG="v0.46.0")
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp, "install.sh")
        run(["curl", "-q", "--proto", "=https", "--proto-redir", "=https", "-fsSL",
             "--max-time", "50", "-o", str(script), url], env=env, timeout=60)
        if hashlib.sha256(script.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{tool} installer changed. Review upstream before updating the checksum.")
        run(["bash" if tool == "rakazo" else "sh", str(script)], folder, env, timeout=1200)


def t3_binary():
    program = shutil.which("t3")
    fallback = Path.home() / ".local/bin/t3"
    return program or (str(fallback) if fallback.is_file() else None)


def t3(apply):
    cli = t3_binary()
    if not cli and apply:
        launcher = Path.home() / ".local/bin/t3"
        if launcher.is_symlink() or launcher.exists() or (Path.home()/".t3").exists() or os.getenv("T3CODE_HOME"):
            raise ValueError("Existing T3 state. Locate its CLI or repair that installation first.")
        install("t3", Path.home())
        cli = t3_binary()
        if not cli:
            raise ValueError("Check ~/.local/bin/t3 after installation")
    if not cli:
        return "missing"
    version = run([cli, "--version"])
    if not version.lower().startswith("t3 "):
        raise ValueError("unrecognized T3 CLI")
    return dict(binary=cli, version=version, next="Verify the running server and signed-in provider")


def port_in_use(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def healthy():
    conn = http.client.HTTPConnection("127.0.0.1", 3100, timeout=2)
    try:
        conn.request("GET", "/internal/health")
        response = conn.getresponse()
        return response.status == 200 and json.loads(response.read(8192)).get("ok") is True
    except (OSError, ValueError, http.client.HTTPException, AttributeError):
        return False
    finally:
        conn.close()


def rakazo(apply, folder):
    if os.getenv("RAKAZO_ORIGIN"):
        return "Existing origin configured. Verify it and the selected bot with setup.py --check"
    if port_in_use(3100) or port_in_use(5173):
        if healthy() and port_in_use(5173):
            return "Existing service at 127.0.0.1:5173. Confirm ownership and bot in the app."
        raise ValueError("Local ports 3100 or 5173 occupied. No changes made.")
    folder = (folder or private_base(apply) / "rakazo").expanduser().absolute()
    if folder.exists() or folder.is_symlink():
        raise ValueError("Existing Rakazo directory. Inspect it and resume its own Compose project.")
    if any((p / ".git").exists() for p in folder.resolve().parents):
        raise ValueError("Use --folder outside Git for private Rakazo state.")
    env = clean()
    if os.getenv("DOCKER_HOST") or os.getenv("DOCKER_CONTEXT"):
        raise ValueError("Confirm a local Docker context before installing")
    if not shutil.which("docker"):
        raise ValueError("Install and start local Docker Engine 26+ with the Compose plugin")
    endpoint = run(["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], env=env)
    if not endpoint.startswith("unix://"):
        raise ValueError("Local Docker Engine required")
    try:
        version = run(["docker", "version", "--format", "{{.Server.Version}}"], env=env)
    except sp.SubprocessError:
        raise ValueError("Start the local Docker engine and retry Rakazo setup") from None
    if int(version.split(".")[0]) < 26:
        raise ValueError("Docker Engine 26 or newer required")
    run(["docker", "compose", "version"], env=env)
    for resource in ("container", "volume", "network"):
        if run(["docker", resource, "ls", *(["-a"] if resource == "container" else []),
                "-q", "--filter", "label=com.docker.compose.project=rakazo"], env=env):
            raise ValueError("Existing Rakazo Compose project. Inspect its folder before continuing.")
    if not apply:
        return "Ready to install in " + str(folder)
    folder.mkdir(mode=0o700, parents=True)
    install("rakazo", folder)
    for _ in range(60):
        if healthy() and port_in_use(5173):
            return "Ready at http://127.0.0.1:5173. Finish first login, model and bot setup."
        time.sleep(2)
    raise ValueError("Startup unconfirmed. Inspect the existing Compose project before retrying.")


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--tools", nargs="+", choices=SOURCES, default=list(SOURCES))
    p.add_argument("--folder", type=Path)
    a = p.parse_args()
    if a.apply and (sys.platform not in ("darwin", "linux") or os.geteuid() == 0):
        sys.exit("Use a non-root macOS or Linux shell for local installation")
    report = {}
    failed = False
    for tool in dict.fromkeys(a.tools):
        try:
            report[tool] = t3(a.apply) if tool == "t3" else rakazo(a.apply, a.folder)
        except (OSError, sp.SubprocessError, ValueError) as e:
            failed = True
            report[tool] = {"blocked": str(e) if isinstance(e, ValueError)
                            else "Check local dependencies and existing state before retrying",
                            "cause": type(e).__name__}
    print(json.dumps(report, indent=2))
    sys.exit(int(failed))


if __name__ == "__main__":
    main()
