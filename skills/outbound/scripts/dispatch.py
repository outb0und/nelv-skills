"""Launch exactly one fit and one timing thread per reviewed research pass in T3 Code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

from install import t3_binary
from start import save


def command(cli, *args, prompt=None):
    return sp.run([cli, *args], input=prompt, text=True, capture_output=True, check=True,
                  timeout=90).stdout


def prepare(cli, project):
    try:
        command(cli, "thread", "list", "--project", str(project), "--json")
    except sp.CalledProcessError as e:
        if "No T3 Code project matches" not in (e.stderr + e.stdout):
            raise ValueError("Start T3 locally, then check the signed-in provider and project")
        command(cli, "project", "add", str(project), "--title", "Outbound " + project.name)
        command(cli, "thread", "list", "--project", str(project), "--json")


def start_server(cli, project):
    # Explicitly requested local process only. No public host, background service or browser.
    try:
        prepare(cli, project)
        return
    except ValueError:
        pass
    child = sp.Popen([cli, "--no-browser", "--host", "127.0.0.1",
                      "--auto-bootstrap-project-from-cwd", str(project)], cwd=project,
                     stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL,
                     env={k: v for k, v in os.environ.items()
                          if k in ("PATH", "HOME", "LANG", "USER", "TMPDIR", "T3CODE_HOME", "CODEX_HOME")},
                     start_new_session=True)
    for _ in range(25):
        if child.poll() is not None:
            break
        time.sleep(1)
        try:
            prepare(cli, project)
            return
        except ValueError:
            continue
    raise ValueError("Check local T3 startup and provider sign-in before proceeding")


def submit(cli, project, role, batch, provider, model, effort):
    task = (project / (role + ".md")).read_text(encoding="utf-8")
    digest = hashlib.sha256(json.dumps([task, provider, model, effort]).encode()).hexdigest()
    receipt = project / f"t3-{batch}-{role}.json"
    if receipt.is_symlink():
        raise ValueError("unexpected link")
    if receipt.exists():
        prev = json.loads(receipt.read_text())
        if prev.get("digest") != digest:
            raise ValueError("pass changed. Review earlier threads before using a new batch")
        if not prev.get("threadId"):
            raise ValueError("launch uncertain. Inspect existing T3 threads before any retry")
        return prev
    title = f"Outbound {role} · {batch}"
    args = ["thread", "start", str(project), "-", "--title", title, "--json"]
    if provider:
        args += ["--provider", provider, "--model", model]
    if effort:
        args += ["--option", "reasoningEffort=" + effort]
    result = dict(title=title, digest=digest)
    with receipt.open("x") as f:
        json.dump(result, f)
    value = json.loads(command(cli, *args, prompt=task))
    record = value.get("thread", value)
    thread = record.get("threadId")
    if not thread:
        raise ValueError("missing thread id. Inspect T3 before retrying")
    result["threadId"] = thread
    save(receipt, json.dumps(result))
    return result


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("--batch", default="first")
    p.add_argument("--provider")
    p.add_argument("--model")
    p.add_argument("--effort", choices=("low", "medium", "high", "xhigh"))
    p.add_argument("--start-server", action="store_true")
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--launch", action="store_true")
    args = p.parse_args()
    project = args.project.expanduser().resolve()
    if project.stat().st_mode & 0o077 or not re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", args.batch):
        sys.exit("use a private project and a stable batch slug")
    if bool(args.provider) != bool(args.model) or (args.effort and not args.model):
        sys.exit("provide both --provider and --model for a model override")
    for filename in ("fit.md", "timing.md", "brief.json"):
        path = project / filename
        if not path.is_file() or path.is_symlink():
            sys.exit("prepare a complete local brief with start.py first")
    facts = json.loads((project / "brief.json").read_text())
    if facts.get("mode") == "offline":
        sys.exit("offline brief, no threads or services started")
    cli = t3_binary()
    if not cli:
        sys.exit("T3 missing. See install.py")
    if args.start_server:
        start_server(cli, project)
    if args.prepare or args.launch:
        prepare(cli, project)
    if not args.launch:
        print(json.dumps({"launched": False, "project": str(project),
                          "prepared": args.prepare or args.start_server}))
        return
    if not all(facts.get(k) for k in ("offer", "market", "buyer")):
        sys.exit("finish the buyer and market brief before launching")
    for role in ("fit", "timing"):
        print(json.dumps(submit(cli, project, role, args.batch, args.provider,
                                args.model, args.effort)), flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sp.SubprocessError) as e:
        sys.exit(str(e) if isinstance(e, ValueError) else
                 "Inspect the T3 project and any launch receipts before retrying.")
