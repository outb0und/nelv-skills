"""Workspace-scoped buying units and contact aliases. No fuzzy company merges."""

import hashlib
import os
import re
import urllib.parse

SCHEMA = """
CREATE TABLE IF NOT EXISTS account_keys(k TEXT PRIMARY KEY,account TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS account_lookup ON account_keys(account);
CREATE TABLE IF NOT EXISTS people(k TEXT PRIMARY KEY,person TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS people_lookup ON people(person);
CREATE TABLE IF NOT EXISTS person_holds(person TEXT,reason TEXT,ref TEXT, PRIMARY KEY(person,reason,ref));
CREATE TABLE IF NOT EXISTS excluded_domains(domain TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS memberships(campaign TEXT,contact TEXT,account TEXT,person TEXT,
    status TEXT,updated TEXT,PRIMARY KEY(campaign,contact));
CREATE INDEX IF NOT EXISTS by_person ON memberships(person);
CREATE INDEX IF NOT EXISTS by_unit ON memberships(account);
CREATE TABLE IF NOT EXISTS checkpoints(offer TEXT,scope TEXT,asof TEXT,state TEXT,details TEXT,
    PRIMARY KEY(offer,scope));
CREATE TABLE IF NOT EXISTS reviews(offer TEXT,account TEXT,batch TEXT,decision TEXT,ref TEXT,PRIMARY KEY(offer,account));
CREATE TABLE IF NOT EXISTS investigations(offer TEXT,run TEXT,manifest TEXT,seq INTEGER,source TEXT,
    status TEXT,task TEXT,updated TEXT,result TEXT,PRIMARY KEY(offer,run,seq));
CREATE UNIQUE INDEX IF NOT EXISTS unique_task ON investigations(task) WHERE task IS NOT NULL;
CREATE TABLE IF NOT EXISTS pipeline_flags(k TEXT PRIMARY KEY,value TEXT);
CREATE TABLE IF NOT EXISTS signals(offer TEXT,signal TEXT,event TEXT,account TEXT,kind TEXT,
    occurred TEXT,expires TEXT,verdict TEXT,PRIMARY KEY(offer,signal,event));
CREATE TABLE IF NOT EXISTS actions(offer TEXT,event TEXT,account TEXT,person TEXT,channel TEXT,
    campaign TEXT,contact TEXT,reason TEXT,review TEXT,PRIMARY KEY(offer,event));
"""
PERSONAL = {
    "gmail.com",
    "googlemail.com",
    "outlook.com",
    "icloud.com",
    "hotmail.com",
    "yahoo.com",
    "proton.me",
    "protonmail.com",
    "live.com",
    "aol.com",
    "msn.com",
    "me.com",
}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def domain(value):
    raw = (value or "").strip()
    if not raw:
        return ""
    parsed = urllib.parse.urlsplit(raw if "://" in raw else "//" + raw)
    if (
        parsed.scheme not in ("", "http", "https")
        or parsed.username is not None
        or not parsed.hostname
    ):
        return ""
    host = parsed.hostname.lower().rstrip(".").removeprefix("www.").encode("idna").decode()
    if (
        "." not in host
        or len(host) > 253
        or not all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in host.split(".")
        )
    ):
        return ""
    return host


def normalized(account):
    raw = account.strip()
    if not raw:
        raise ValueError("missing account")
    site = domain(raw) if "." in raw and "@" not in raw and ("://" in raw or ":" not in raw) else ""
    return site or raw


def unit(db, row, save=True):
    """Opaque IDs survive migration. Require explicit partition on a shared domain."""
    raw = (row.get("account") or "").strip()
    given = row.get("website") or row.get("domain")
    site = domain(given)
    if given and not site:
        raise ValueError("invalid company website")
    email = (row.get("email") or "").casefold().strip()
    if not site and not raw and email.count("@") == 1:
        site = domain(email.split("@")[1])
    if site in PERSONAL:
        site = ""
    part = (row.get("unit") or "").strip()
    if part and not site:
        raise ValueError("a buying unit requires a company domain")
    if part:
        if raw and normalized(raw) == site:
            raise ValueError("use a separate stable ID for the subsidiary")
        site = site + "#unit:" + digest(part.casefold())[:24]
    keys = list(dict.fromkeys([normalized(x) for x in [raw, site, *row.get("aliases", [])] if x]))
    if not keys:
        raise ValueError("unresolved company, supply account or website")
    if len(keys) > 50:
        raise ValueError("split the identity review")
    matches = set()
    for k in keys:
        match = db.execute("SELECT account FROM account_keys WHERE k=?", (k,)).fetchone()
        if match:
            matches.add(match[0])
        elif db.execute("SELECT 1 FROM origins WHERE account=? LIMIT 1", (k,)).fetchone():
            matches.add(k)
    if len(matches) > 1:
        raise ValueError("conflicting accounts, review separately")
    if part and raw:
        previous = db.execute(
            "SELECT DISTINCT k FROM account_keys WHERE account=?", (normalized(raw),)
        ).fetchall()
        if any(
            "#unit:" in x[0] and x[0] != site or x[0] == site.split("#unit:")[0] for x in previous
        ):
            raise ValueError("buyer partition conflicts with an existing account")
    value = next(iter(matches), keys[0])
    if save:
        db.executemany(
            "INSERT OR IGNORE INTO account_keys VALUES (?,?)", [(k, value) for k in keys]
        )
    return value


def person(db, row, save=True):
    from channels import profile

    identifiers = []
    email = (row.get("email") or "").strip().casefold()
    if email and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        identifiers.append("email:" + email)
    url = profile(row.get("linkedin") or "")
    if url:
        identifiers.append("linkedin:" + url)
    if row.get("person"):
        identifiers.append("id:" + row["person"].strip())
    if not identifiers:
        return None
    keys = [digest(v) for v in identifiers]
    linked = {
        r[0] for key in keys for r in db.execute("SELECT person FROM people WHERE k=?", (key,))
    }
    if len(linked) > 1:
        raise ValueError("conflicting person identifiers, review separately")
    value = next(iter(linked), "p:" + keys[0])
    if save:
        db.executemany("INSERT OR IGNORE INTO people VALUES(?,?)", [(k, value) for k in keys])
    return value


def block(db, p, reason, ref):
    if p:
        db.execute("INSERT OR IGNORE INTO person_holds VALUES(?,?,?)", (p, reason, ref))


def reason(db, account, p=None, row=None, include_history=True):
    row = row or {}
    hold = db.execute("SELECT reason FROM holds WHERE account=?", (account,)).fetchone()
    if hold:
        return hold[0]
    if p and db.execute("SELECT 1 FROM person_holds WHERE person=?", (p,)).fetchone():
        return "person_hold"
    sites = {
        domain(row.get("website") or row.get("domain")),
        domain((row.get("email") or "").split("@")[-1]),
    }
    sites.update(
        r[0].split("#unit:")[0]
        for r in db.execute("SELECT k FROM account_keys WHERE account=?", (account,))
    )
    sites.add(account.split("#unit:")[0])
    for site in sites:
        bits = site.lower().split(".")
        if any(
            db.execute(
                "SELECT 1 FROM excluded_domains WHERE domain=?", (".".join(bits[i:]),)
            ).fetchone()
            for i in range(len(bits) - 1)
        ):
            return "domain_block"
    if (
        include_history
        and db.execute(
            "SELECT 1 FROM memberships WHERE account=? OR person=? LIMIT 1", (account, p)
        ).fetchone()
    ):
        return "prior_campaign"
    return None


def check_review(db, account):
    r = db.execute(
        "SELECT decision FROM reviews WHERE account=? AND offer=?",
        (account, os.environ["NELV_OFFER_ID"]),
    ).fetchone()
    return "needs_review" if r and r[0] != "accept" else None


def require_current(db):
    import datetime as dt

    flag = db.execute("SELECT value FROM pipeline_flags WHERE k='sync'").fetchone()
    if not flag:
        return
    offer = os.environ["NELV_OFFER_ID"]
    if flag[0] == "pending":
        raise ValueError("sync incomplete, run sync before routing")
    row = db.execute("SELECT value FROM pipeline_flags WHERE k=?", ("fresh:" + offer,)).fetchone()
    if not row or dt.datetime.now(dt.timezone.utc) >= dt.datetime.fromisoformat(row[0]):
        raise ValueError("sync expired or missing for this offer, refresh before routing")


def signal_check(db, offer, account, signal_id, event_id):
    from datetime import datetime, timezone

    from outcomes import instant

    m = db.execute(
        """SELECT occurred,expires FROM signals
         WHERE offer=? AND signal=? AND event=? AND account=? AND verdict='match'""",
        (offer, signal_id, event_id, account),
    ).fetchone()
    if not m or not m["occurred"] or not m["expires"]:
        return "signal_unverified"
    if not instant(m["occurred"]) <= datetime.now(timezone.utc) < instant(m["expires"]):
        return "outside_signal_window"
    return None
