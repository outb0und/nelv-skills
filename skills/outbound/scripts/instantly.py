"""Build an Instantly API v2 email draft. No recipient, mailbox, import or activation endpoint."""
import argparse
from contextlib import closing
import hashlib
import html
import http.client
import json
import os
import re
import sys
import uuid

import memory


def text(value, field):
    if not isinstance(value, str) or not value.strip() or "\0" in value or len(value) > 16000:
        raise ValueError("invalid " + field)
    return value.strip()


def payload(spec):
    if not isinstance(spec, dict) or set(spec) != {"name", "timezone", "days", "from", "to", "emails"}:
        raise ValueError("provide only the draft fields in references/instantly.md")
    days = spec["days"]
    if (not isinstance(days, list) or not days or
            any(type(d) is not int or d not in range(7) for d in days)):
        raise ValueError("select day indices from the Instantly schedule")
    times = {k: spec[k] for k in ("from", "to")}
    if not all(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", t) for t in times.values()) or times["from"] >= times["to"]:
        raise ValueError("invalid local times")
    zone = text(spec["timezone"], "timezone")
    if not re.fullmatch(r"[A-Za-z]+/[\w+-]+(?:/[\w+-]+)?", zone):
        raise ValueError("use a supported Instantly timezone")
    schedule = dict(name="Review", timezone=zone, timing=times,
                    days={str(d): d in days for d in range(7)})
    steps = []
    last = -1
    if not isinstance(spec["emails"], list) or not spec["emails"]:
        raise ValueError("provide email steps")
    for item in spec["emails"]:
        if not isinstance(item, dict) or set(item) != {"day", "subject", "body"}:
            raise ValueError("use email steps only")
        day = item["day"]
        if type(day) is not int or not last < day <= 366 or (not steps and day != 0):
            raise ValueError("use increasing absolute days starting at zero")
        subject = text(item["subject"], "subject")
        if "\n" in subject or "\r" in subject:
            raise ValueError("use a single-line subject")
        body = "<br/>".join(html.escape(line, quote=False)
                            for line in text(item["body"], "body").splitlines())
        if steps:
            # Instantly measures the delay *after* this step, before the next one.
            steps[-1]["delay"] = day - last
        steps.append(dict(type="email", variants=[dict(subject=subject, body=body)],
                          delay=0, delay_unit="days"))
        last = day
    return dict(name=text(spec["name"], "campaign name"), campaign_schedule=dict(schedules=[schedule]),
                sequences=[dict(steps=steps)], stop_on_reply=True, stop_on_auto_reply=True,
                link_tracking=False, open_tracking=False)


def request(key, body):
    with closing(http.client.HTTPSConnection("api.instantly.ai", timeout=30)) as conn:
        conn.request("POST", "/api/v2/campaigns", body=body, headers={
            "Content-Type": "application/json", "Authorization": "Bearer " + key})
        response = conn.getresponse()
        if response.status not in (200, 201):
            raise RuntimeError(f"Instantly HTTP {response.status}")
        record = json.loads(response.read(2000000))
        if type(record.get("status")) is not int or record["status"] != 0 or record.get("email_list"):
            raise ValueError("verify draft status and senders in Instantly")
        return str(uuid.UUID(record["id"]))


def execute(spec, approved=None):
    data = payload(spec)
    body = memory.encode(data).encode()
    digest = hashlib.sha256(body).hexdigest()
    if not approved:
        return {"draft": data, "sha256": digest, "submitted": False}
    if approved != digest:
        raise ValueError("draft differs from the reviewed preview")
    key = memory.required(os.environ, "INSTANTLY_API_KEY")
    offer = memory.required(os.environ, "NELV_OFFER_ID")
    if os.getenv("NELV_WORKSPACE_ID") == "local-preview":
        raise ValueError("select a real workspace first")
    with closing(memory.connect()) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS instantly_drafts(
            digest TEXT PRIMARY KEY, offer TEXT, status TEXT, campaign TEXT)""")
        if not db.execute("INSERT OR IGNORE INTO instantly_drafts VALUES(?,?,'pending',NULL)",
                          (digest, offer)).rowcount:
            row = db.execute("SELECT status,campaign FROM instantly_drafts WHERE digest=?", (digest,)).fetchone()
            return dict(row, submitted=False, reused=True)
        try:
            cid = request(key, body)
        except Exception as exc:
            db.execute("UPDATE instantly_drafts SET status='unknown' WHERE digest=?", (digest,))
            raise RuntimeError("Verify the original draft in Instantly before retrying. " +
                               type(exc).__name__) from None
        db.execute("UPDATE instantly_drafts SET status='draft',campaign=? WHERE digest=?", (cid, digest))
        return dict(submitted=True, status="draft", campaign=cid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create-draft", metavar="APPROVED_SHA256")
    try:
        print(json.dumps(execute(json.load(sys.stdin), parser.parse_args().create_draft), indent=2))
    except (ValueError, KeyError, TypeError, RuntimeError, OSError) as exc:
        sys.exit(str(exc))
