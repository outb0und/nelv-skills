#!/usr/bin/env python3
"""US trucking companies whose insurance was just canceled (or that just applied for authority), with the owner's
name, email, phone, fleet size, the insurer that dropped them and the day. Public FMCSA data, no key, no login.

    python3 pull.py                                   # canceled and suspended in the last 30 days, no new policy yet
    python3 pull.py --covered                         # the opposite: a new policy is on file, still suspended
    python3 pull.py --days 7 --states TX,OK,LA        # fresh ones in three states
    python3 pull.py --min-trucks 2 --max-trucks 20    # skip one-truck owners
    python3 pull.py --mode new                        # applied for authority, not approved yet
    python3 pull.py --new                             # every morning: only the ones that aren't in an earlier file here

Sources, all on data.transportation.gov and matched by USDOT number: yu5v-wbh6 (suspensions), az4n-8mr2 (owner and
trucks), 3uet-3z4i (canceled policies) and c5y8-a4uz (policies on file).
"""
import argparse, collections, csv, datetime as dt, glob, json, re, shutil, ssl, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://data.transportation.gov/resource/"
CARRIER = "op_auth_type like 'Motor Carrier of Property%'"
LAPSED = "reason like 'Involuntary Suspension - insurance%'"
BACK = "(reason like 'Reinstated%' or reason like 'Discontinued%')"
BRANDS = {"Progressive": ("PROGRESSIVE", "UNITED FINANCIAL CASUALTY", "ARTISAN & TRUCKERS", "ARTISAN AND TRUCKERS", "DRIVE NEW JERSEY",
                          "NATIONAL CONTINENTAL", "BLUE HILL SPECIALTY"),
          "Geico": ("GEICO",), "Berkshire Hathaway": ("BERKSHIRE HATHAWAY",)}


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


def query(dataset, **soql):
    url = BASE + dataset + ".json?" + urllib.parse.urlencode({"$" + k: v for k, v in soql.items()})
    for attempt in range(5):
        try:
            return json.loads(download(url, 60))
        except Exception as e:                      # the portal answers 429 or times out when it is busy
            if attempt == 4:
                sys.exit(f"data.transportation.gov is not answering ({e}). Try again in a few minutes.")
            time.sleep(2 ** (attempt + 1))


def events(where):
    rows, page = [], 0
    while True:
        got = query("yu5v-wbh6", select="usdot_number,docket_number,status_change_date,reason", where=where,
                    order="usdot_number,status_change_date", limit=50000, offset=page * 50000)
        rows += got
        page += 1
        if len(got) < 50000:
            return rows


def name(raw):
    words = [w for w in re.sub(r"[^A-Za-z' \-]", " ", raw or "").split() if w.upper().strip(".") not in
             {"MR", "MRS", "MS", "DR", "JR", "SR", "II", "III", "OWNER", "PRESIDENT", "CEO"}]
    nice = [("-".join(p.capitalize() for p in w.split("-"))) for w in words if w.strip("-'")]
    first = next((w for w in nice if len(w) > 1), "")
    return first, (nice[-1] if len(nice) > 1 and nice[-1] != first else "")


def company(raw):
    """What you'd call them in an email: no LLC, no INC, no shouting."""
    short = re.sub(r"[,.]?\s+(L\.?L\.?C|INC|CORP|CORPORATION|CO|LTD|LP|LLP)\.?$", "", (raw or "").strip(), flags=re.I).strip(" ,.")
    return " ".join(w if w in ("&",) else w.upper() if len(w) <= 3 and not re.search("[AEIOU]", w.upper()) else w.capitalize() for w in short.split())


def insurer(raw):
    """The name the owner knows, not the legal entity: PROGRESSIVE NORTHERN INSURANCE COMPANY = Progressive."""
    s = " ".join((raw or "").upper().split())
    for brand, names in BRANDS.items():
        if any(n in s for n in names):
            return brand
    s = re.split(r"\(|;|,|\bRISK RETENTION GROUP\b|\bRRG\b", s)[0].strip(" .")
    while re.search(r"\s(INC|LLC|LTD|CORP|CORPORATION|CO|COMPANY)\.?$", s):
        s = s.rsplit(None, 1)[0].strip(" .")
    short = re.sub(r"\s(INSURANCE|INS)\.?$", "", s)
    s = short if " " in short else s                      # "Canal Insurance", but "Old Republic"
    return " ".join(w if w in ("DB", "MS", "OOIDA", "&") else w.lower() if w in ("OF", "AND") else "-".join(p.capitalize() for p in w.split("-")) for w in s.split())


def policies(dots, today):
    """Per USDOT number: who canceled last and when, and the liability policy that is on file now, if there is one."""
    batches = [dots[i:i + 100] for i in range(0, len(dots), 100)]
    ids = lambda b: "usdot_number in(" + ",".join(f"'{d}'" for d in b) + ")"
    with ThreadPoolExecutor(6) as ex:
        gone = ex.map(lambda b: query("3uet-3z4i", select="usdot_number,cancl_effective_date,insurance_company_name", limit=5000,
                                      where=ids(b) + " and filing_status_reason='CANCEL' and ins_type_desc like 'BIPD%'"), batches)
        live = ex.map(lambda b: query("c5y8-a4uz", select="usdot_number,effective_date,insurance_company_name", limit=5000,
                                      where=ids(b) + " and ins_type_code='1' and ins_class_code!='E'"), batches)
        canceled, on_file, now = {}, {}, today.strftime("%Y%m%d")
        for r in (r for rows in gone for r in rows):
            day = r.get("cancl_effective_date") or ""
            if canceled.get(r["usdot_number"], ("",))[0] < day <= now:
                canceled[r["usdot_number"]] = (day, insurer(r.get("insurance_company_name")))
        for r in (r for rows in live for r in rows):
            day = r.get("effective_date") or ""
            if on_file.get(r["usdot_number"], ("",))[0] < day:
                on_file[r["usdot_number"]] = (day, insurer(r.get("insurance_company_name")))
    return canceled, on_file


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["lapsed", "new"], default="lapsed")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--states", default="", help="TX,OK,LA (default: all)")
    ap.add_argument("--min-trucks", type=int, default=1)
    ap.add_argument("--max-trucks", type=int, default=100)
    ap.add_argument("--covered", action="store_true", help="only the ones with a new policy on file that are still suspended")
    ap.add_argument("--new", action="store_true", help="leave out companies that are already in an earlier file in this folder")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    today = dt.date.today()
    since = (today - dt.timedelta(days=a.days)).strftime("%Y%m%d")
    event = LAPSED if a.mode == "lapsed" else "reason='Initial Status'"
    solved = BACK if a.mode == "lapsed" else "(reason='Granted' or reason='GRANTED' or reason like 'Withdrawn%' or reason='DISMISSED')"
    with ThreadPoolExecutor(2) as ex:
        hit, fixed = ex.map(events, [f"{CARRIER} and {event} and status_change_date>='{since}'",
                                     f"{CARRIER} and {solved} and status_change_date>='{since}'"])
    last, done = {}, collections.defaultdict(str)
    for r in hit:
        if r["status_change_date"] >= last.get(r["usdot_number"], ("",))[0]:
            last[r["usdot_number"]] = (r["status_change_date"], r.get("docket_number", ""))
    for r in fixed:
        done[r["usdot_number"]] = max(done[r["usdot_number"]], r["status_change_date"])
    still = [d for d, (day, _) in last.items() if done[d] < day]      # solved the same day or later = out
    print(f"{len(last):,} companies in the last {a.days} days, {len(last) - len(still):,} already sorted, {len(still):,} left", file=sys.stderr)
    batches = [still[i:i + 100] for i in range(0, len(still), 100)]
    with ThreadPoolExecutor(6) as ex:
        census = [r for rows in ex.map(lambda b: query("az4n-8mr2", where="dot_number in(" + ",".join(f"'{d}'" for d in b) + ")", limit=1000), batches) for r in rows]
    shared = collections.Counter((r.get("email_address") or "").lower() for r in census)
    states = {s.strip().upper() for s in a.states.split(",") if s.strip()}
    match = {r["dot_number"]: r for r in census if (not states or r.get("phy_state") in states)
             and a.min_trucks <= max(int(r.get("power_units") or 0), 1) <= a.max_trucks}
    canceled, on_file = policies(list(match), today) if a.mode == "lapsed" else ({}, {})
    if a.mode == "lapsed":
        print(f"{len(match):,} match your states and fleet size: {len(on_file):,} already have a new policy on file, {len(match) - len(on_file):,} have nothing", file=sys.stderr)
    out = []
    for dot, r in match.items():
        if a.mode == "lapsed" and (dot in on_file) != a.covered:
            continue
        email, trucks = (r.get("email_address") or "").strip().lower(), int(r.get("power_units") or 0)
        if shared[email] > 2 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email):
            email = ""                                    # one address on many companies = a filing service, not the owner
        day = dt.datetime.strptime(last[dot][0], "%Y%m%d").date()
        first, surname = name(r.get("company_officer_1"))
        row = {"company": company(r.get("legal_name")), "legal_name": r.get("legal_name") or "", "first_name": first, "last_name": surname, "email": email,
                    "phone": r.get("phone") or "", "cell": r.get("cell_phone") or "", "city": (r.get("phy_city") or "").title(),
                    "state": r.get("phy_state") or "", "trucks": trucks, "drivers": r.get("total_drivers") or "",
                    "event_date": day.isoformat(), ("suspended_on" if a.mode == "lapsed" else "applied_on"): f"{day:%B} {day.day}", "days_ago": (today - day).days, "usdot": dot, "mc": last[dot][1],
                    "check": f"https://safer.fmcsa.dot.gov/query.asp?searchtype=ANY&query_type=queryCarrierSnapshot&query_param=USDOT&query_string={dot}"}
        if a.mode == "lapsed":
            for label, (when, who) in (("canceled", canceled.get(dot, ("", ""))), ("covered", on_file.get(dot, ("", "")))):
                when = dt.datetime.strptime(when, "%Y%m%d").date() if when else None
                row[label + "_by"], row[label + "_on"] = who, f"{when:%B} {when.day}" if when else ""
            if not a.covered:
                del row["covered_by"], row["covered_on"]
        out.append(row)
    out.sort(key=lambda r: (r["days_ago"], -r["trucks"], r["usdot"]))
    path = a.out or f"truckers-{a.mode}-{today.isoformat()}.csv"
    if a.new:
        seen = set()
        for old in glob.glob(f"truckers-{a.mode}-*.csv"):
            if old != path:
                with open(old, newline="", encoding="utf-8") as f:
                    seen |= {r.get("usdot") for r in csv.DictReader(f)}
        print(f"{sum(r['usdot'] in seen for r in out):,} were already in an earlier file", file=sys.stderr)
        out = [r for r in out if r["usdot"] not in seen]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]) if out else ["company"])
        w.writeheader()
        w.writerows(out)
    print(f"{len(out):,} rows -> {path} | {sum(bool(r['email']) for r in out):,} with an email, {sum(bool(r['phone']) for r in out):,} with a phone, "
          f"{sum(r['trucks'] > 1 for r in out):,} with 2+ trucks", file=sys.stderr)


if __name__ == "__main__":
    main()
