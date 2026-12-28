"""Initialize one private workspace. Optional Codex registration and read-only checks."""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

import memory
import rakazo
from sync import Nelv, segment


def register(name, url, key_var):
    data = subprocess.run(
        ["codex", "mcp", "list", "--json"], capture_output=True, check=True, text=True, timeout=30
    )
    for entry in json.loads(data.stdout):
        if entry["name"] == name:
            if entry["transport"].get("url") != url:
                raise ValueError("existing MCP name uses a different address: " + name)
            if entry.get("enabled") is False:
                raise ValueError("existing MCP server disabled: " + name)
            return "existing, verify sign-in"
    subprocess.run(
        ["codex", "mcp", "add", name, "--url", url, "--bearer-token-env-var", key_var],
        capture_output=True,
        check=True,
        timeout=30,
    )
    return "registered, reload your Codex session"


def t3_info():
    if not shutil.which("t3"):
        return "CLI not installed"
    r = subprocess.run(["t3", "mcp", "url"], capture_output=True, text=True, timeout=15)
    if r.returncode:
        return "no active MCP URL"
    parts = urlsplit(r.stdout.strip())
    if not parts.hostname or not parts.path.endswith("/mcp"):
        return "unrecognized address"
    return (
        "HTTPS" if parts.scheme == "https" else "local"
    ) + " MCP address available, reverse OAuth pairing unverified"


def private_base(create=True):
    home = Path.home().resolve()
    base = home / ".nelv"
    if sys.platform == "darwin" and any((p / ".git").exists() for p in (home, *home.parents)):
        base = Path("/Users/Shared") / (".nelv-" + str(os.getuid()))
        if create:
            base.mkdir(mode=0o700, exist_ok=True)
        if base.is_symlink() or (base.exists() and
                (base.stat().st_uid != os.getuid() or base.stat().st_mode & 0o077)):
            raise ValueError("Choose a private location outside Git with --root or --folder")
    return base


def configure(a):
    os.umask(0o077)
    for k in (a.workspace, a.offer):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,119}", k):
            raise ValueError("use stable workspace and offer slugs")
    root = (Path(a.root).expanduser() if a.root else private_base() / "outbound").resolve()
    if any((parent / ".git").exists() for parent in (root, *root.parents)):
        raise ValueError("keep the run directory outside source control")
    root.mkdir(exist_ok=True, mode=0o700, parents=True)
    if root.stat().st_mode & 0o077:
        raise ValueError("choose a private directory with mode 0700")
    path = root / (a.workspace + ".sqlite")
    if path.is_symlink():
        raise ValueError("unexpected database link")
    env = dict(
        SKILL=str(Path(__file__).resolve().parents[1]),
        NELV_WORKSPACE_ID=a.workspace,
        NELV_OFFER_ID=a.offer,
        NELV_OUTBOUND_DB=str(path),
    )
    if a.bot and not a.rakazo:
        raise ValueError("--bot requires --rakazo")
    if a.rakazo:
        os.environ["RAKAZO_ORIGIN"] = a.rakazo
        origin = rakazo.endpoint().geturl()
        if any(c.isspace() or c == "\\" for c in origin):
            raise ValueError("invalid Rakazo origin")
        env["RAKAZO_ORIGIN"] = origin
        if a.bot:
            env["RAKAZO_BOT_ID"] = segment(a.bot)
    os.environ.update(env)
    report = dict(database=str(path), pdf_reader=bool(shutil.which("pdftotext")))
    with closing(memory.connect()) as db:
        report["existing_accounts"] = db.execute(
            "SELECT count(*) FROM origins WHERE offer=?", (a.offer,)
        ).fetchone()[0]
    envfile = root / (a.workspace + "." + a.offer + ".sh")
    lines = ["export " + k + "=" + shlex.quote(value) for k, value in env.items()]
    if "RAKAZO_ORIGIN" not in env:
        lines.append("unset RAKAZO_ORIGIN")
    if "RAKAZO_BOT_ID" not in env:
        lines.append("unset RAKAZO_BOT_ID")
    content = "\n".join(lines) + "\n"
    if envfile.is_symlink():
        raise ValueError("unexpected environment file link")
    if envfile.exists() and envfile.read_text() != content and not a.replace_env:
        raise ValueError("environment differs, review before --replace-env")
    with tempfile.NamedTemporaryFile("w", dir=root, delete=False) as f:
        f.write(content)
    os.replace(f.name, envfile)
    report["activate"] = "source " + shlex.quote(str(envfile))
    if a.check:
        if os.environ.get("NELV_API_KEY"):
            with closing(Nelv()) as n:
                n.verify()
            report["nelv"] = "workspace verified"
        else:
            report["nelv"] = "NELV_API_KEY needed for background sync"
        if a.rakazo and os.environ.get("RAKAZO_API_KEY"):
            bots = rakazo.models()
            if a.bot and not any(b["id"] == a.bot for b in bots):
                raise ValueError("unknown Rakazo bot")
            report["rakazo"] = "bot verified" if a.bot else "choose --bot using rakazo.py models"
        elif a.rakazo:
            report["rakazo"] = "missing RAKAZO_API_KEY"
        report["t3"] = t3_info()
    if a.register_codex:
        report["nelv_mcp"] = register("nelv", "https://app.nelv.io/api/v1/mcp", "NELV_API_KEY")
        if a.rakazo:
            report["rakazo_mcp"] = register("rakazo", origin + "/api/mcp", "RAKAZO_API_KEY")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--offer", required=True)
    parser.add_argument("--root", help="Private directory outside source control")
    parser.add_argument("--rakazo", help="Trusted self-hosted origin without a path")
    parser.add_argument("--bot")
    parser.add_argument("--replace-env", action="store_true")
    parser.add_argument(
        "--register-codex", action="store_true", help="Add missing user-level MCP entries"
    )
    parser.add_argument(
        "--check", action="store_true", help="Read-only workspace, bot and T3 discovery"
    )
    try:
        print(json.dumps(configure(parser.parse_args()), indent=2))
    except subprocess.SubprocessError:
        sys.exit("CLI check failed. Verify the installed T3 and Codex commands.")
    except (ValueError, RuntimeError, OSError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
