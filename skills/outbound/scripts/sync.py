"""Replay Nelv's public GET endpoints into local history. No campaign mutations."""

import argparse
import datetime as dt
import http.client
import json
import os
import re
import sys
import time
from collections import Counter
from contextlib import closing, contextmanager
from urllib.parse import urlencode

import identity
import memory
from outcomes import instant


def segment(s):
    if not isinstance(s, str) or not re.fullmatch(r"[\w-]{1,128}", s, re.ASCII):
        raise ValueError("bad resource ID")
    return s


class Nelv:
    def __init__(self):
        self.key = memory.required(os.environ, "NELV_API_KEY")
        self.conn = None

    def close(self):
        if self.conn:
            self.conn.close()

    def get(self, path, params=None):
        if self.conn is None:
            self.conn = http.client.HTTPSConnection("app.nelv.io", timeout=30)
        self.conn.request(
            "GET",
            "/api/v1/external/" + path + "?" + urlencode(params or {}),
            headers={"Authorization": "Bearer " + self.key},
        )
        r = self.conn.getresponse()
        if r.status != 200:
            raise RuntimeError(
                f"Nelv HTTP {r.status} for {path.split('/')[0]}. Retry-After {r.getheader('Retry-After', 'unspecified')}."
            )
        data = r.read(12000001)
        if len(data) > 12000000:
            raise ValueError("page too large, lower page size")
        return json.loads(data)

    def verify(self):
        data = self.get("workspaces")["data"]
        if len(data) != 1 or data[0]["id"] != os.environ["NELV_WORKSPACE_ID"]:
            raise ValueError("wrong Nelv workspace")

    def pages(self, path, **params):
        seen = set()
        page_size = 50
        for page in range(1, 10001):
            r = self.get(path, dict(page=page, page_size=page_size, **params))
            meta = r["pagination"]
            rows = r["data"]
            if (
                meta.get("page") != page
                or type(meta.get("has_more")) is not bool
                or not isinstance(rows, list)
            ):
                raise ValueError("partial pagination")
            for item in rows:
                key = segment(item["id"])
                if key in seen:
                    raise ValueError("paging drift, refresh from the beginning")
                seen.add(key)
            yield rows
            if not meta["has_more"]:
                if meta.get("total") is not None and meta["total"] != len(seen):
                    raise ValueError("incomplete result count")
                return
            if not rows:
                raise ValueError("empty continuation")
            if meta.get("next_cursor"):
                params["cursor"] = meta["next_cursor"]
        raise ValueError("too many pages")


@contextmanager
def atomic(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def link(db, row):
    cf = row.get("custom_fields") or {}
    fields = dict(
        email=row.get("email"),
        linkedin=row.get("linkedin"),
        website=row.get("website"),
        person=cf.get("outbound_person"),
        account=cf.get("outbound_account"),
        unit=cf.get("outbound_unit"),
    )
    p = identity.person(db, fields)
    if not p:
        raise ValueError("unresolved person")
    try:
        account = identity.unit(db, fields)
    except ValueError as exc:
        if not str(exc).startswith("unresolved company"):
            raise
        account = "unresolved:" + p
    return account, p


def event(db, offer, account, kind, ref, at=None, **info):
    payload = dict(account=account, kind=kind, id=ref, **info)
    if at:
        payload["at"] = at
    memory.record(db, offer, payload)


def lead(db, offer, cid, item, counts, in_scope):
    aid, p = link(db, item)
    if aid.startswith("unresolved:"):
        counts["unresolved_accounts"] += 1
    uid = segment(item["id"])
    status = item["status"]
    db.execute(
        "INSERT OR REPLACE INTO memberships VALUES(?,?,?,?,?,?)",
        (cid, uid, aid, p, status, item.get("updated_at")),
    )
    if in_scope:
        memory.remember(db, offer, aid, "existing")
        at = item.get("last_contacted_at")
        if at:
            event(
                db,
                offer,
                aid,
                "sent",
                "touch:" + uid + ":" + at,
                at,
                person_key=p,
                campaign=cid,
                channel="unspecified",
            )
    kind = {
        "replied": "reply",
        "unsubscribed": "opt_out",
        "won": "customer",
        "bounced": "blocked",
    }.get(status)
    if kind:
        identity.block(db, p, kind, "lead:" + uid)
        if in_scope:
            # Updated-at is not a close date. Require a dated CRM win for conversion credit.
            if kind == "customer":
                kind = "open_deal"
            event(db, offer, aid, kind, "lead:" + uid + ":" + kind, campaign=cid, person_key=p)
        elif not memory.held(db, aid) or kind == "opt_out":
            db.execute("INSERT OR REPLACE INTO holds VALUES(?,?,?)", (aid, kind, memory.now()))
    return aid, p


def reply(db, offer, row, counts, scope):
    rid = segment(row["id"])
    cid = row.get("campaign_id")
    uid = row.get("contact_id")
    member = db.execute(
        "SELECT account,person FROM memberships WHERE campaign=? AND contact=?", (cid, uid)
    ).fetchone()
    if member:
        account, p = member
    elif row.get("contact_email"):
        account, p = link(db, dict(email=row["contact_email"]))
    else:
        account, p = "unresolved:reply:" + rid, None
        counts["unmatched_replies"] += 1
    channel = row.get("channel") or "unknown"
    status = row.get("lead_status")
    ref = "reply:" + rid
    opt = status == "unsubscribe" or row.get("sentiment_category") == "unsubscribe"
    kind = "opt_out" if opt else "reply"
    identity.block(db, p, kind, ref)
    if cid in scope:
        event(
            db,
            offer,
            account,
            "reply",
            ref,
            row["received_at"],
            channel=channel,
            person_key=p,
            campaign=cid,
        )
        change = {"meeting_booked": "booked", "closed_won": "open_deal"}.get(status)
        if opt:
            change = "opt_out"
        if change:
            event(
                db,
                offer,
                account,
                change,
                ref + ":" + change,
                channel=channel,
                campaign=cid,
                person_key=p,
            )
    elif not memory.held(db, account) or opt:
        db.execute("INSERT OR REPLACE INTO holds VALUES(?,?,?)", (account, kind, memory.now()))
    # Queue human/native reconciliation. Never convert a different buyer's reply into a lead status.
    db.execute(
        """INSERT OR IGNORE INTO actions VALUES(?,?,?,?,?,?,?,?,NULL)""",
        (offer, ref + ":" + kind, account, p, channel, cid, uid, kind),
    )


def blacklist(db, r):
    if r.get("email"):
        p = identity.person(db, dict(email=r["email"]))
        if not p:
            raise ValueError("bad suppression address")
        identity.block(db, p, "blocked", "block:" + r["id"])
    if r.get("domain"):
        site = identity.domain(r["domain"])
        if not site:
            raise ValueError("bad suppression domain")
        db.execute("INSERT OR IGNORE INTO excluded_domains VALUES(?)", (site,))
    if not r.get("domain") and not r.get("email"):
        raise ValueError("empty blocklist entry")


def signal(db, offer, sid, r, days):
    site = identity.domain((r.get("company") or {}).get("website"))
    account = identity.unit(db, {"website": site}) if site else None
    t = instant(r["happened_at"]).isoformat() if r.get("happened_at") else None
    expires = (instant(t) + dt.timedelta(days=days)).isoformat() if t else None
    db.execute(
        "INSERT OR REPLACE INTO signals VALUES(?,?,?,?,?,?,?,?)",
        (offer, sid, r["id"], account, r.get("type"), t, expires, r.get("verdict")),
    )


def sync(db, api, config):
    from locking import single_writer

    with single_writer(db, "sync"):
        return refresh(db, api, config)


def refresh(db, api, config):
    offer = memory.required(os.environ, "NELV_OFFER_ID")
    scope = {segment(s) for s in config["campaigns"]}
    if not scope:
        raise ValueError("choose campaigns for this offer")
    age = config.get("max_age_minutes", 60)
    if not 1 <= age <= 1440:
        raise ValueError("invalid sync expiry")
    since = memory.now()
    count = Counter()
    signature = identity.digest(memory.encode(config))

    def batch(rows, kind, func):
        with atomic(db):
            for r in rows:
                func(r)
            count[kind] += len(rows)

    with atomic(db):
        db.execute("INSERT OR REPLACE INTO pipeline_flags VALUES('sync','pending')")
        db.execute("DELETE FROM pipeline_flags WHERE k=?", ("fresh:" + offer,))
        db.execute(
            "INSERT OR REPLACE INTO checkpoints VALUES(?,?,?,'pending','{}')",
            (offer, signature, since),
        )
    api.verify()
    for rows in api.pages("blacklist"):
        batch(rows, "suppressions", lambda r: blacklist(db, r))
    campaigns = set(scope)
    if config.get("workspace_history") is True:
        for query in ({}, {"status": "archived"}):
            for rows in api.pages("campaigns", **query):
                campaigns.update(segment(r["id"]) for r in rows)
    for cid in sorted(campaigns):
        campaign = api.get("campaigns/" + cid)["data"]
        if campaign["id"] != cid:
            raise ValueError("campaign mismatch")
        count["campaigns"] += 1
        with atomic(db):
            db.execute(
                "INSERT OR REPLACE INTO pipeline_flags VALUES(?,?)",
                ("campaign:" + cid, memory.encode(dict(status=campaign["status"], seen=since))),
            )
        for rows in api.pages("campaigns/" + cid + "/leads"):
            batch(rows, "leads", lambda r: lead(db, offer, cid, r, count, cid in scope))
            if config.get("email_history") is True and cid in scope:
                for r in rows:
                    uid = r["id"]
                    account, person = db.execute(
                        "SELECT account,person FROM memberships WHERE campaign=? AND contact=?",
                        (cid, uid),
                    ).fetchone()
                    for page in api.pages("leads/" + uid + "/emails"):
                        with atomic(db):
                            for e in page:
                                if e.get("sent_at") and e["status"] in (
                                    "sent",
                                    "delivered",
                                    "opened",
                                    "clicked",
                                    "replied",
                                ):
                                    event(
                                        db,
                                        offer,
                                        account,
                                        "sent",
                                        "email:" + e["id"],
                                        e["sent_at"],
                                        channel="email",
                                        person_key=person,
                                        campaign=cid,
                                    )
                                    count["emails"] += 1
    # Re-read even archived and already-read rows. Old threads can acquire new labels.
    for rows in api.pages("replies", include_archived="true"):
        batch(rows, "replies", lambda r: reply(db, offer, r, count, scope))
    with atomic(db):
        db.execute("DELETE FROM signals WHERE offer=?", (offer,))
    for sid, days in config.get("signals", {}).items():
        if type(days) is not int or not 1 <= days <= 365:
            raise ValueError("invalid signal lifetime")
        for rows in api.pages(
            "signals/" + segment(sid) + "/matches", fields="companies", verdict="match"
        ):
            batch(rows, "matches", lambda r: signal(db, offer, sid, r, days))
    with atomic(db):
        count["signal_sources"] = len(config.get("signals", {}))
        until = (instant(since) + dt.timedelta(minutes=age)).isoformat()
        state = "review" if count["unmatched_replies"] else "complete"
        db.execute(
            "INSERT OR REPLACE INTO checkpoints VALUES(?,?,?,?,?)",
            (offer, signature, since, state, memory.encode(count)),
        )
        db.execute(
            "INSERT OR REPLACE INTO pipeline_flags VALUES('sync',?)",
            (state if state == "complete" else "pending",),
        )
        if state == "complete":
            db.execute(
                "INSERT OR REPLACE INTO pipeline_flags VALUES(?,?)", ("fresh:" + offer, until)
            )
    return dict(
        as_of=since,
        counts=count,
        status=state,
        pending_actions=db.execute(
            "SELECT count(*) FROM actions WHERE review IS NULL AND offer=?", (offer,)
        ).fetchone()[0],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config")
    parser.add_argument("--watch-seconds", type=int)
    parser.add_argument("--until", help="ISO end timestamp with zone, required for recurring reads")
    args = parser.parse_args()
    with open(args.config, encoding="utf8") as f:
        config = json.load(f)
    if args.watch_seconds is not None and (args.watch_seconds < 60 or not args.until):
        parser.error("watch requires at least 60 seconds and a stop date")
    end = instant(args.until).timestamp() if args.until else None
    with closing(memory.connect()) as db:
        while end is None or time.time() < end:
            with closing(Nelv()) as api:
                result = sync(db, api, config)
            print(memory.encode(result), flush=True)
            if result["status"] != "complete":
                sys.exit(2)
            if not args.watch_seconds or time.time() + args.watch_seconds >= end:
                break
            time.sleep(args.watch_seconds)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, http.client.HTTPException) as e:
        sys.exit(
            f"Sync stopped ({type(e).__name__}). Check workspace, IDs, pagination and connection. {e if isinstance(e, RuntimeError) else ''}"
        )
