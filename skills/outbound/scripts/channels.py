"""Plan one route per buying unit. Offline preflight only. No imports or sends."""

import contextlib
import json
import os
import re
import sys
import urllib.parse
from collections import Counter


def profile(value):
    try:
        u = urllib.parse.urlsplit(value.strip())
        if (
            u.scheme != "https"
            or not re.fullmatch(r"(?:(?:www|[a-z]{2})\.)?linkedin\.com", u.netloc.lower())
            or not re.fullmatch(r"/in/[\w%-]+/?", u.path)
        ):
            return None
        name = urllib.parse.unquote(u.path.split("/")[2], errors="strict").casefold()
        if not re.fullmatch(r"[\w-]+", name):
            return None
        return "https://www.linkedin.com/in/" + urllib.parse.quote(name)
    except (ValueError, AttributeError):
        return None


def prepare(doc, db=None):
    if db is not None:
        import identity

        identity.require_current(db)
    channel = doc["channel"]
    if channel not in ("email", "linkedin", "multichannel"):
        raise ValueError("choose email, linkedin or multichannel")
    available = set(doc["available"])
    if available - {"email", "linkedin", "multichannel"}:
        raise ValueError("unrecognized channel")
    out = []
    claimed = set()
    ids = set()
    for row in doc["rows"]:
        ident = row["id"].strip()
        if not ident or ident in ids:
            raise ValueError("provide distinct row IDs")
        ids.add(ident)
        account = row["account"].strip()
        person = row["person"].strip()
        blocked = None
        if db is not None and account and person:
            try:
                account = identity.unit(db, row, save=False)
                person = identity.person(db, row, save=False)
                blocked = identity.reason(db, account, person, row) or identity.check_review(
                    db, account
                )
                if row.get("signal") or row.get("signal_event"):
                    blocked = blocked or identity.signal_check(
                        db,
                        os.environ["NELV_OFFER_ID"],
                        account,
                        row.get("signal"),
                        row.get("signal_event"),
                    )
                if db.execute(
                    "SELECT 1 FROM plans WHERE account=? AND offer=? AND status!='closed'",
                    (account, os.environ["NELV_OFFER_ID"]),
                ).fetchone():
                    blocked = blocked or "existing_plan"
            except ValueError:
                blocked = "identity_conflict"
        url = profile(row.get("linkedin", ""))
        email = row.get("email", "").strip().casefold()
        tier = row.get("tier", "unchecked")
        usable = bool(
            re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
            and (tier == "valid" or (tier == "catch_all" and doc.get("include_catch_all") is True))
        )
        keys = {
            ("account", account),
            ("person", person),
            ("supplied_person", row["person"].strip()),
        }
        if url:
            keys.add(("profile", url))
        if usable:
            keys.add(("email", email))
        route = None
        if row.get("replied") or row.get("booked") or row.get("opt_out") or row.get("blocked"):
            blocked = "stop_all_channels"
        if row.get("review_required") and not row.get("review_ref"):
            blocked = "needs_review"
        if (row.get("signal") or row.get("signal_event")) and db is None:
            blocked = "signal_unverified"
        if blocked:
            reason = blocked
        elif not account or not person or row.get("eligible") is not True:
            reason = "check_fit_and_suppression"
        elif keys & claimed:
            reason = "already_routed"
        elif channel == "email":
            route = "email" if usable else None
            reason = "email_unavailable"
        elif channel == "linkedin":
            route = "linkedin" if url else None
            reason = "profile_unavailable"
        else:
            route = (
                "multichannel"
                if url and usable
                else "linkedin"
                if url
                else "email"
                if usable
                else None
            )
            reason = "missing_usable_channel"
        if route and route not in available:
            route, reason = None, "requested_channel_unavailable"
        if route:
            claimed.update(keys)
        out.append(
            dict(
                id=ident,
                account=account,
                person=person,
                route=route or "hold",
                reason=None if route else reason,
                profile=url if route in ("linkedin", "multichannel") else None,
                email_tier=tier,
            )
        )
        if route and doc.get("steps"):
            out[-1]["flow"] = flow(doc["steps"], row, route)
    return dict(preview_only=True, counts=dict(Counter(item["route"] for item in out)), rows=out)


def flow(steps, row, route):
    """Simulate a mixed sequence with actual eligibility, relative days and acceptance time."""
    if row.get("replied") or row.get("opt_out") or row.get("blocked") or row.get("booked"):
        return []
    day = 0
    connected = row.get("connected") is True
    pending = row.get("pending") is True
    accepted = row.get("accepted_day")
    reply = row.get("reply_day")
    planned = []
    seen = set()
    for s in steps:
        action = s["action"]
        if action not in ("invite", "message", "inmail", "email"):
            raise ValueError("unknown action")
        delay = s["delay_days"]
        if type(delay) is not int or delay < 0:
            raise ValueError("bad delay")
        if route != "multichannel" and route != ("email" if action == "email" else "linkedin"):
            continue
        day += delay
        if reply is not None and day >= reply:
            break
        if accepted is not None and day >= accepted:
            connected = True
        status = "preview"
        if action == "invite":
            if action in seen:
                raise ValueError("duplicate invite")
            if pending or connected:
                status = "skip"
            else:
                pending = True
        elif action == "message" and not connected:
            status = "skip_unconnected"
        elif action == "inmail":
            if action in seen:
                raise ValueError("duplicate InMail")
            if row.get("inmail_allowed") is not True:
                status = "skip"
        seen.add(action)
        planned.append(dict(action=action, day=day, status=status))
    return planned


if __name__ == "__main__":
    try:
        import memory

        doc = json.load(sys.stdin)
        if os.environ.get("NELV_OUTBOUND_DB"):
            with contextlib.closing(memory.connect()) as db:
                print(json.dumps(prepare(doc, db), indent=2))
        else:
            print(json.dumps(dict(prepare(doc), history_unchecked=True), indent=2))
    except (ValueError, TypeError, KeyError, AttributeError):
        sys.exit("Check the channel, capabilities and row fields. No changes were made.")
