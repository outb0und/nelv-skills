"""Cohorts are distinct eligible buying units. Never infer that a booking was held."""

import json
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone


def instant(s):
    v = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if not v.tzinfo:
        raise ValueError("use ISO timestamps with a timezone")
    return v.astimezone(timezone.utc)


def learn(db, offer, req):
    end = instant(req["as_of"]) if req.get("as_of") else datetime.now(timezone.utc)
    days = int(req.get("days", 90))
    maturity = int(req.get("maturity_days", 14))
    currency = req.get("currency", "USD")
    if not 0 <= maturity < days <= 3650:
        raise ValueError("invalid cohort window")
    start = end - timedelta(days=days)
    mature = end - timedelta(days=maturity)
    # First explicit eligibility starts the cohort. Outcomes may arrive weeks later.
    units = {}
    for account, kind, ts, raw in db.execute(
        """SELECT account,kind,occurred,payload FROM events
            WHERE offer=? AND occurred<=? ORDER BY occurred,seq""",
        (offer, end.isoformat()),
    ):
        at = instant(ts)
        item = json.loads(raw)
        if kind == "eligible":
            units.setdefault(
                account,
                dict(
                    at=at,
                    source=item.get("source") or "unknown",
                    rule=item.get("rule") or "unknown",
                    signal=item.get("signal") or "none",
                    channel=item.get("channel") or "unassigned",
                    paid={},
                    customer=False,
                ),
            )
            continue
        u = units.get(account)
        if not u:
            continue
        if kind == "sent" and at >= u["at"]:
            u.setdefault("contact", at)
            if u["channel"] == "unassigned":
                u["channel"] = item.get("channel") or "unassigned"
        if not u.get("contact") or at <= u["contact"]:
            continue
        if kind in ("qualified_held", "booked"):
            u[kind] = True
        if kind in ("won", "customer", "payment"):
            u["customer"] = True
        if kind == "payment" and item.get("currency") == currency:
            amount = item.get("amount_minor")
            if type(amount) is not int or not item.get("payment_id"):
                raise ValueError("payment requires amount_minor and payment_id")
            u["paid"][item["payment_id"]] = amount

    def empty():
        return dict(
            eligible=0,
            contacted=0,
            booked=0,
            held=0,
            customers=0,
            paid_minor=0,
            mature_contacted=0,
            mature_held=0,
            mature_customers=0,
            mature_paid_minor=0,
        )

    groups = defaultdict(empty)
    for u in units.values():
        if u["at"] < start:
            continue
        for dim in ("source", "rule", "signal", "channel", "offer"):
            k = offer if dim == "offer" else u[dim]
            row = groups[dim, k]
            row["eligible"] += 1
            if "contact" not in u:
                continue
            row["contacted"] += 1
            held = int(u.get("qualified_held", False))
            paid = sum(u["paid"].values())
            row["held"] += held
            row["booked"] += int(u.get("booked", False))
            row["customers"] += int(u["customer"])
            row["paid_minor"] += paid
            if u["contact"] <= mature:
                row["mature_contacted"] += 1
                row["mature_held"] += held
                row["mature_customers"] += int(u["customer"])
                row["mature_paid_minor"] += paid
    result = dict(
        as_of=end.isoformat(),
        currency=currency,
        days=days,
        maturity_days=maturity,
        source={},
        signal={},
        rule={},
        channel={},
        offer={},
    )
    for (dim, k), r in groups.items():
        r["held_per_eligible"] = r["held"] / r["eligible"]
        n = r["mature_contacted"]
        r["held_per_mature_contact"] = r["mature_held"] / n if n else None
        r["customer_per_mature_contact"] = r["mature_customers"] / n if n else None
        result[dim][k] = r
    return result


def rank(db, offer, names, opts):
    """Shrink small samples towards aggregate outcomes. Keep exploration explicit."""
    import memory

    info = learn(db, offer, opts)
    total = info["offer"].get(offer, {})

    def rates(r):
        n = r.get("mature_contacted", 0)
        return [
            (r.get("mature_" + field, 0) + prior * base) / (n + prior)
            for field, base, prior in [
                ("held", 0.05, 20),
                ("customers", 0.01, 20),
                ("paid_minor", 0, 20),
            ]
        ]

    baseline = rates(total)
    stats = {x["source"]: x for x in memory.report(db, offer)["sources"]}
    result = []
    for name in names:
        s = stats.get(name, {})
        cohort = info["source"].get(name, {})
        n = cohort.get("mature_contacted", 0)
        meetings, buyers, revenue = [
            (cohort.get("mature_" + field, 0) + 20 * baseline[i]) / (n + 20)
            for i, field in enumerate(("held", "customers", "paid_minor"))
        ]
        productivity = (s.get("new_qualified", 0) + 1) / (s.get("account_checks", 0) + 3)
        cost = s.get("credits_per_new")
        signal = (meetings + 3 * buyers) / max(0.001, baseline[0] + 3 * baseline[1])
        if baseline[2] > 0:
            signal *= max(0.5, min(2, math.sqrt(max(0, revenue) / baseline[2])))
        score = productivity * signal / (1 + (cost or 0))
        result.append(
            dict(
                source=name,
                score=round(score, 6),
                mature_contacts=n,
                credits_per_new=cost,
                new_qualified=s.get("new_qualified", 0),
                checks=s.get("account_checks", 0),
            )
        )
    return sorted(result, key=lambda r: (-r["score"], r["source"]))
