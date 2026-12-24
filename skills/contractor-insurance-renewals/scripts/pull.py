#!/usr/bin/env python3
"""Contractors whose insurance runs out soon and who haven't renewed yet, with the owner's name and phone, the insurer,
the day it ends and, in Washington, the insurance agency that sold it. Public license data, no key, no login.

    python3 pull.py                                # Washington, policies that end in the next 45 days
    python3 pull.py --agencies                     # which agencies have the most customers up for renewal
    python3 pull.py --agency "smith insurance"     # only the customers of that agency
    python3 pull.py --month 2027-01 --city Seattle,Tacoma
    python3 pull.py --state OR                     # Oregon, no agency name in that file

Sources: data.wa.gov ciwg-agsx (policies) and m8qx-ubtq (contractors), data.oregon.gov g77e-6bhs.
"""
import argparse, collections, csv, datetime as dt, json, re, shutil, ssl, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

PAGE = 50000
BRANDS = {"Progressive": ("PROGRESSIVE", "UNITED FINANCIAL CASUALTY", "ARTISAN & TRUCKERS", "ARTISAN AND TRUCKERS"),
          "Next Insurance": ("NEXT INSURANCE",), "CBIC": ("CONTRACTORS BONDING", "CBIC"), "State Farm": ("STATE FARM",), "Hiscox": ("HISCOX",), "Travelers": ("TRAVELERS",),
          "Berkshire Hathaway": ("BERKSHIRE HATHAWAY",), "Liberty Mutual": ("LIBERTY MUTUAL",), "Hartford": ("HARTFORD FIRE", "HARTFORD UNDERWRITERS", "HARTFORD CASUALTY", "THE HARTFORD", "TWIN CITY FIRE")}
AGENCIES = {"HUB International": "HUB INTERNATIONAL", "Arthur J. Gallagher": "ARTHUR J GALLAGHER", "Marsh": "MARSH", "Brown & Brown": "BROWN & BROWN", "USI Insurance": "USI ",
            "Alliant Insurance": "ALLIANT", "Liberty Mutual": "LIBERTY MUTUAL", "Next Insurance": "NEXT INS", "Propel Insurance": "PROPEL", "Lockton": "LOCKTON", "Acrisure": "ACRISURE"}


def download(url, timeout=60):
    """Some Pythons ship without root certificates. When that happens, let curl do it: it uses the system's own."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=timeout) as r:
            return r.read()
    except urllib.error.URLError as e:
        if not isinstance(getattr(e, "reason", None), ssl.SSLError) or not shutil.which("curl"):
            raise
    out = subprocess.run(["curl", "-sSL", "--globoff", "--max-time", str(timeout), "-w", "%{http_code}", url], capture_output=True)
    if out.returncode:
        raise OSError(out.stderr.decode("utf-8", "ignore").strip() or "curl failed")
    body, status = out.stdout[:-3], int(out.stdout[-3:])
    if status >= 400:
        raise urllib.error.HTTPError(url, status, "HTTP %d" % status, None, None)
    return body


def rows(host, dataset, select, where):
    got, page = [], 0
    while True:
        url = f"https://{host}/resource/{dataset}.json?" + urllib.parse.urlencode(
            {"$select": select, "$where": where, "$order": ":id", "$limit": PAGE, "$offset": page * PAGE})
        for attempt in range(5):
            try:
                part = json.loads(download(url, 90))
                break
            except Exception as e:                  # the portal answers 429 or times out when it is busy
                if attempt == 4:
                    sys.exit(f"{host} is not answering ({e}). Try again in a few minutes.")
                time.sleep(2 ** (attempt + 1))
        got += part
        page += 1
        if len(part) < PAGE:
            return got


def cap(word):
    """MCINELLY = McInelly, O'BRIEN = O'Brien, MASON-WEST = Mason-West."""
    def one(p):
        p = p.capitalize()
        return "Mc" + p[2:].capitalize() if re.match(r"Mc[a-z]{3}", p) else re.sub(r"^([OD]')(\w)", lambda m: m.group(1) + m.group(2).upper(), p)
    return "-".join(one(p) for p in word.split("-"))


def title(words, keep=()):
    """Shouted names in normal letters. Short words without a vowel are initials: DJM, HVAC, JR."""
    return " ".join(w if w == "&" or w.upper() in keep else w.upper() if re.fullmatch(r"(?i)I{1,3}|IV|[^AEIOU\d]{2,3}|HVAC|WA|USA|([A-Z]\.)+[A-Z]?", w) and w.upper() not in ("THE", "BY", "MY", "SKY", "DRY", "MR", "DR", "ST", "MT")
                    else w.lower() if n and w.upper() in ("OF", "AND", "THE", "FOR", "BY") else cap(w) for n, w in enumerate(words))


def person(raw):
    """Washington writes LAST, FIRST M. and Oregon writes FIRST MIDDLE LAST."""
    clean = lambda s: [w for w in re.sub(r"[^A-Za-z' \-]", " ", s).split() if w.upper() not in {"JR", "SR", "II", "III", "IV", "MR", "MRS", "MS"}]
    if "," in (raw or ""):
        last, first = (clean(p) for p in raw.split(",", 1))
    else:
        words = clean(raw or "")
        first, last = words[:-1] or words, words[-1:] if len(words) > 1 else []
    return next((cap(w) for w in first if len(w) > 1), ""), " ".join(cap(w) for w in last)


def company(raw):
    """What you'd call them on the phone: no LLC, no INC, no shouting."""
    s = re.sub(r"[,.]?\s+(L\.?L\.?C|INC|CORP|CORPORATION|LTD|LP|LLP|PLLC)\b.*$", "", " ".join((raw or "").split()).strip(" !*"), flags=re.I)
    return title(re.sub(r"[,.]?\s+CO\.?$", "", s, flags=re.I).strip(" ,.").split())


def insurer(raw):
    """The name on the contractor's papers without the legal ending: OHIO SECURITY INS CO = Ohio Security."""
    s = re.sub(r"^(SL|RRG) - ", "", " ".join((raw or "").upper().replace(".", " ").split()))
    for brand, names in BRANDS.items():
        if any(n in s for n in names):
            return brand
    cut, s = len(s) >= 29, re.split(r"\(|;|,", s)[0].strip()       # Washington cuts names at 30 characters
    words = re.sub(r"\s+(CO|COMPANY)\s+(OF|TH)\b.*$", "", s).split()
    if cut and len(words) > 2:
        words[-1] = next((w for w in ("INSURANCE", "COMPANY", "CASUALTY", "UNDERWRITERS", "CORPORATION") if w.startswith(words[-1])), words[-1])
    words = [{"CAS": "CASUALTY", "INS": "INSURANCE", "MUT": "MUTUAL", "NATL": "NATIONAL"}.get(w, w) for w in words]
    while len(words) > 1 and words[-1] in {"INC", "LLC", "LTD", "CORP", "CORPORATION", "CO", "COMPANY", "COMP", "COMPA", "COMPAN", "US", "RRG"} or len(words) > 2 and words[-1] == "INSURANCE":
        words.pop()
    return title(words, ("AXIS", "AIG", "CNA", "USA", "RLI", "HDI", "QBE", "EMC"))


def agency(raw):
    """One name per firm, without the office codes: HUB INTERNATIONAL Bothell = HUB International."""
    s = " ".join((raw or "").split())
    for firm, start in AGENCIES.items():
        if s.upper().startswith(start):
            return firm
    s = re.sub(r"\s+(#?\d{3,}|INC|LLC|CORP)\.?$", "", s, flags=re.I).strip(" ,.-")
    full = {"INS": "Insurance", "AGNCY": "Agency", "AGCY": "Agency", "AGY": "Agency", "SRVCS": "Services", "SVCS": "Services", "SRVC": "Services", "SERV": "Services", "SRVCES": "Services"}
    return title([full.get(w.upper().strip(".,"), w) for w in s.split()], ("USI", "HUB", "AAA", "AIC", "USA"))


def washington(start, end):
    policy, active = "data.wa.gov", "licensestatus='A' and expirationdate"
    with ThreadPoolExecutor(3) as ex:
        soon = ex.submit(rows, policy, "ciwg-agsx", "contractorlicensenumber,insurancecompany,insuranceagencyname,effectivedate,expirationdate",
                         f"{active} between '{start}T00:00:00' and '{end}T23:59:59'")
        later = ex.submit(rows, policy, "ciwg-agsx", "contractorlicensenumber", f"{active}>'{end}T23:59:59'")
        firms = ex.submit(rows, policy, "m8qx-ubtq", "contractorlicensenumber,businessname,primaryprincipalname,phonenumber,city,state,specialtycode1desc",
                          "contractorlicensestatus='ACTIVE'")
        soon, later, firms = soon.result(), {r["contractorlicensenumber"] for r in later.result()}, {r["contractorlicensenumber"]: r for r in firms.result()}
    last = {}
    for r in soon:
        k = r["contractorlicensenumber"]
        newest = lambda x: (x["expirationdate"], x.get("effectivedate") or "", x.get("insuranceagencyname") or "")
        if k not in last or newest(r) > newest(last[k]):
            last[k] = r
    out = []
    for k, r in last.items():
        f = firms.get(k)
        if k in later or not f:                      # a policy that ends later is on file = already renewed
            continue
        out.append((k, f.get("businessname"), f.get("primaryprincipalname"), f.get("phonenumber"), f.get("city"), f.get("state"),
                    f.get("specialtycode1desc"), r.get("insurancecompany"), r.get("insuranceagencyname"), r["expirationdate"][:10]))
    return out, sum(k in later for k in last)


def oregon(start, end):
    months, d = set(), start
    while d <= end:
        months.add(f"ins_exp_date like '{d:%m}/%/{d:%Y}'")
        d += dt.timedelta(days=1)
    seen = {}
    for r in rows("data.oregon.gov", "g77e-6bhs", "license_number,full_name,rmi_name,phone_number,city,state,endorsement_text,ins_company,ins_exp_date", " or ".join(sorted(months))):
        day = dt.datetime.strptime(r["ins_exp_date"], "%m/%d/%Y").date()
        if start <= day <= end:
            seen.setdefault(r["license_number"], (r["license_number"], r.get("full_name"), r.get("rmi_name"), r.get("phone_number"), r.get("city"),
                                                  r.get("state"), r.get("endorsement_text"), r.get("ins_company"), "", day.isoformat()))
    return list(seen.values()), 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", choices=["WA", "OR"], default="WA")
    ap.add_argument("--days", type=int, default=45, help="policies that end between today and this many days from now")
    ap.add_argument("--month", default="", help="2027-01 = policies that end in January 2027 (instead of --days)")
    ap.add_argument("--agency", default="", help="part of an agency's name (Washington)")
    ap.add_argument("--agencies", action="store_true", help="list the agencies with the most customers up for renewal and stop")
    ap.add_argument("--city", default="", help="Seattle,Tacoma (default: all)")
    ap.add_argument("--local", action="store_true", help="only contractors with an address in that state (1 in 6 is based elsewhere)")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    today = dt.date.today()
    start, end = today, today + dt.timedelta(days=a.days)
    if a.month:
        start = dt.datetime.strptime(a.month, "%Y-%m").date()
        end = (start + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
    if a.state == "OR" and (a.agency or a.agencies):
        sys.exit("Oregon doesn't publish the agency. Use --state WA for that.")
    found, renewed = (washington if a.state == "WA" else oregon)(start, end)
    cities = {c.strip().upper() for c in a.city.split(",") if c.strip()}
    out, called = [], set()
    for lic, firm, who, phone, city, state, trade, ins, sold_by, ends in sorted(found, key=lambda r: (r[-1], r[0])):
        if cities and (city or "").upper().strip() not in cities or a.agency and a.agency.upper() not in f"{sold_by} {agency(sold_by)}".upper():
            continue
        phone = re.sub(r"\D", "", phone or "")
        phone = phone if len(phone) >= 10 else ""
        if a.local and state != a.state or phone in called:      # same phone = same people, one call is enough
            continue
        called |= {phone} if phone else set()
        first, last = person(who)
        day = dt.date.fromisoformat(ends)
        out.append({"company": company(firm), "first_name": first, "last_name": last, "phone": phone, "city": (city or "").title().strip(), "state": state or "",
                    "trade": (trade or "").capitalize(), "insurer": insurer(ins), "agency": agency(sold_by), "policy_ends": f"{day:%B} {day.day}",
                    "days_left": (day - today).days, "end_date": ends, "license": lic})
    out.sort(key=lambda r: (r["end_date"], r["license"]))
    period = f"{start:%B} {start.day} to {end:%B} {end.day}, {end.year}"
    if a.agencies:
        top = collections.Counter(r["agency"] for r in out if r["agency"])
        print(f"Agencies with the most contractors whose policy ends {period}:")
        for who, n in top.most_common(30):
            print(f"{n:5}  {who}")
        return
    path = a.out or f"contractors-{a.state}-{a.month or today.isoformat()}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]) if out else ["company"])
        w.writeheader()
        w.writerows(out)
    print(f"Policies that end {period}: {len(out):,} contractors" + (f" ({renewed:,} others already have a newer policy and were dropped)" if renewed else "")
          + f" -> {path} | {sum(bool(r['phone']) for r in out):,} with a phone, {sum(bool(r['first_name']) for r in out):,} with a name"
          + (f", {sum(bool(r['agency']) for r in out):,} show the agency" if a.state == "WA" else ""), file=sys.stderr)
    for r in out[:5]:
        print(" | ".join(str(r[k]) for k in ("company", "first_name", "last_name", "phone", "city", "insurer", "agency", "policy_ends")))


if __name__ == "__main__":
    main()
