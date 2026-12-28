#!/usr/bin/env python3
"""Puts real people into the emails and finds what would be embarrassing. No keys, no internet, nothing to install.

python3 check_emails.py outbound/emails.json outbound/leads.json [--show 3]

emails.json  {"steps": [{"step": 1, "variant": "A", "delay_days": 0, "subject": "...", "body": "..."}]}
leads.json   [{"first_name": "Ana", "company": "Oleana", "fact": "..."}]
"""

import argparse
import json
import re
import sys

from scripts.copy_quality import inspect

VAR = re.compile(r"\{\{\s*([^{}|]+?)\s*(?:\|([^{}]*))?\}\}")
SPIN = re.compile(r"\{([^{}]*\|[^{}]*)\}")
SENDER = {"sender_name", "sender_first_name", "sender_last_name", "sender_email", "signature"}
TIRED = [
    "i hope this",
    "hope you're well",
    "hope you are well",
    "just checking in",
    "just following up",
    "circling back",
    "touching base",
    "quick question",
    "i came across",
    "i stumbled",
    "game changer",
    "game-changer",
    "cutting-edge",
    "synergy",
    "unlock",
    "supercharge",
    "elevate your",
    "leverage",
    "revolutionize",
    "in today's",
    "pick your brain",
]
LEGAL = re.compile(r"\b(inc|llc|ltd|gmbh|corp|s\.?l\.?|s\.?a\.?s?|ltda|pty|plc|co)\.?$", re.I)


def fill(text, lead):
    empty = set()

    def one(m):
        name, fallback = m.group(1).strip(), m.group(2)
        if name in SENDER:
            return f"[{name}]"
        value = lead.get(name)
        if value is None or not str(value).strip():
            if fallback is None:
                empty.add(name)
            return fallback or ""
        return str(value).strip()

    # Resolve choices before interpolation so merge fields cannot add new syntax.
    from scripts.copy_quality import versions

    return VAR.sub(one, next(versions(text))), empty


def main():
    p = argparse.ArgumentParser(description="Check the emails with real people")
    p.add_argument("emails")
    p.add_argument("leads")
    p.add_argument(
        "--show", type=int, default=3, help="how many people to show the first email for (3)"
    )
    p.add_argument(
        "--mode",
        choices=("personal", "broad"),
        default="personal",
        help="Use broad only for intentionally shared copy.",
    )
    a = p.parse_args()
    try:
        steps = json.load(open(a.emails, encoding="utf-8"))["steps"]
        leads = json.load(open(a.leads, encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit(f"Can't read the files: {e!r}")
    if not steps or not leads:
        sys.exit("One of the files is empty.")

    fix, look = [], []
    steps = sorted(steps, key=lambda s: (int(s["step"]), s.get("variant", "A")))
    if sorted({int(s["step"]) for s in steps}) != list(
        range(1, max(int(s["step"]) for s in steps) + 1)
    ):
        fix.append("The steps have to go 1, 2, 3 without a gap.")
    seen = {}
    for s in steps:
        name = f"Email {s['step']}{s.get('variant', 'A')}"
        subject, body = s.get("subject") or "", s.get("body") or ""
        raw = f"{subject}\n{body}"
        try:
            fix.extend(
                inspect(
                    name,
                    body,
                    subject,
                    leads,
                    fill,
                    SENDER,
                    int(s["step"]) == 1,
                    a.mode == "personal",
                )
            )
        except ValueError as exc:
            sys.exit(str(exc))
        if int(s["step"]) == 1 and not subject.strip():
            fix.append(f"{name}: no subject.")
        if len(subject.split()) > 6:
            look.append(
                f"{name}: the subject has {len(subject.split())} words. 2 to 4 look like a colleague."
            )
        if int(s["step"]) > 1 and (type(s.get("delay_days")) is not int or s["delay_days"] <= 0):
            fix.append(f"{name}: no delay_days, it would go out right after the one before.")
        if raw.count("{{") != raw.count("}}") or re.search(r"\[[A-Za-z][^\]]*\]", raw):
            fix.append(f"{name}: a broken variable or a [blank] is still in there.")
        if int(s["step"]) == 1 and re.search(r"https?://|www\.", body):
            fix.append(f"{name}: a link in the first email.")
        low = raw.lower().replace("\u2019", "'")
        for t in TIRED:
            if t in low:
                fix.append(f'{name}: "{t}" is in every cold email they get.')
        if "\u2014" in raw or "\u2013" in raw:
            fix.append(f"{name}: a long dash. Use a comma or a full stop.")
        if raw.count("!") > 0:
            look.append(f"{name}: exclamation marks sound like selling.")
        if body.count("?") > 1:
            look.append(f"{name}: {body.count('?')} questions. One is easier to answer.")
        if "?" not in body:
            look.append(f"{name}: no question, so there's nothing to answer.")
        if int(s["step"]) == 1 and not SENDER & {v.strip() for v, _ in VAR.findall(body)}:
            look.append(
                f"{name}: no name under it. Put {{{{sender_first_name}}}} or {{{{signature}}}} at the end."
            )
        if int(s["step"]) == 1 and "signature" not in {v.strip() for v, _ in VAR.findall(body)}:
            look.append(
                f"{name}: people in the US need a postal address under it. Put it into the mailbox signature and write {{{{signature}}}}."
            )
        if body.strip() in seen:
            fix.append(f"{name}: the same text as {seen[body.strip()]}.")
        seen[body.strip()] = name

        holes, longest = {}, 0
        for i, lead in enumerate(leads):
            text, e1 = fill(body, lead)
            _, e2 = fill(subject, lead)
            for v in e1 | e2:
                holes.setdefault(v, []).append(
                    lead.get("email") or lead.get("first_name") or f"row {i + 1}"
                )
            longest = max(longest, len(text.split()))

        for v, who in holes.items():
            fix.append(
                f"{name}: {{{{{v}}}}} is empty for {len(who)} of {len(leads)} ({', '.join(map(str, who[:3]))}). "
                f"Write {{{{{v}|something that works for everybody}}}} or give them another email."
            )
        limit = 80 if int(s["step"]) == 1 else 60
        if longest > limit + 20:
            fix.append(f"{name}: {longest} words for the longest one. Under {limit}.")
        elif longest > limit:
            look.append(f"{name}: {longest} words for the longest one. Under {limit} is better.")
        if a.mode == "personal" and int(s["step"]) == 1 and len(leads) > 1:
            facts = (
                {v for v, _ in VAR.findall(body)}
                - SENDER
                - {"first_name", "last_name", "company", "title"}
            )
            if not facts:
                fix.append(
                    f"{name}: only the name and the company change. There's no fact about them in it."
                )

    used = {
        v.strip()
        for s in steps
        for v, _ in VAR.findall(f"{s.get('subject') or ''}\n{s.get('body') or ''}")
    }
    for i, lead in enumerate(leads):
        who = lead.get("email") or lead.get("first_name") or f"row {i + 1}"
        for v in used - SENDER:
            value = str(lead.get(v) or "").strip()
            if v == "company" and LEGAL.search(value):
                look.append(
                    f'{who}: company "{value}". Nobody says the legal form out loud (clean_names fixes it, free).'
                )
            if len(value) > 3 and value.isupper() and v in ("first_name", "last_name", "company"):
                look.append(f'{who}: {v} "{value}" is all capitals.')
            if re.search("location|city|region", v) and value.lower() in (
                "united states",
                "usa",
                "us",
                "remote",
                "united kingdom",
                "uk",
            ):
                look.append(
                    f'{who}: {v} is "{value}". Read that sentence again, a country is not a city.'
                )
            if value.lower() in ("not found", "none", "n/a", "null", "unknown", "-"):
                fix.append(f'{who}: {v} says "{value}". That would stand in the email.')

    first = next(s for s in steps if int(s["step"]) == 1)
    for lead in leads[: max(a.show, 0)]:
        print(f"--- to {lead.get('first_name', '?')}, {lead.get('company', '?')}")
        print("Subject:", fill(first.get("subject") or "", lead)[0])
        print(fill(first.get("body") or "", lead)[0].strip(), "\n")
    for title, items in (("HAS TO BE FIXED", fix), ("LOOK AT THIS", look)):
        if items:
            print(f"{title} ({len(items)})")
            print("\n".join(f"- {x}" for x in items[:25]))
            if len(items) > 25:
                print(f"- and {len(items) - 25} more")
    if fix:
        sys.exit(1)
    print(
        f"OK ({a.mode}): {len(steps)} emails checked with {len(leads)} people. Now read the ones above out loud."
    )


if __name__ == "__main__":
    main()
