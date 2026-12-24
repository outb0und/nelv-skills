#!/usr/bin/env python3
"""New York City restaurants that did badly on their first inspection and are waiting for the second one, the one that
decides the letter in the window. Phone, address, score and what they were written up for.
Public health inspections (NYC Open Data 43nn-pn8j), no key, no login, nothing to install.

    python3 pull.py                                   # everyone waiting for the second inspection
    python3 pull.py --problem pests --boro Brooklyn   # only the ones a pest control company can fix
    python3 pull.py --max-days 21                     # inspected in the last 3 weeks

Problems: pests, fridge, plumbing, dishwashing, certificate, all
"""
import argparse, collections, csv, datetime as dt, json, re, shutil, ssl, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
FIX = {"04L": ("pests", "mice"), "04K": ("pests", "rats"), "04M": ("pests", "roaches"), "04N": ("pests", "flies"),
       "08A": ("pests", "gaps where pests get in"), "02G": ("fridge", "cold food held too warm"), "02B": ("fridge", "hot food not kept hot"),
       "10B": ("plumbing", "drain or backflow problem"), "10G": ("dishwashing", "dishes not washed properly"),
       "06D": ("dishwashing", "food surfaces not sanitized"), "04A": ("certificate", "no certified food manager on shift")}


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


def get(where):
    url = "https://data.cityofnewyork.us/resource/43nn-pn8j.json?" + urllib.parse.urlencode({
        "$select": "camis,dba,boro,building,street,zipcode,phone,cuisine_description,inspection_date,inspection_type,score,action,violation_code",
        "$where": where, "$limit": 50000, "$order": "inspection_date DESC"})
    for attempt in range(4):
        try:
            return json.loads(download(url, 60))
        except Exception as e:
            if attempt == 3:
                sys.exit(f"NYC Open Data is not answering ({e}). Try again in a few minutes.")
            time.sleep(2 ** (attempt + 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--problem", choices=["pests", "fridge", "plumbing", "dishwashing", "certificate", "all"], default="all")
    ap.add_argument("--max-days", type=int, default=50, help="how long ago the first inspection was")
    ap.add_argument("--boro", default="", help="Manhattan, Brooklyn, Queens, Bronx or Staten Island")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    today = dt.date.today()
    where = f"inspection_date >= '{(today - dt.timedelta(days=a.max_days)).isoformat()}T00:00:00' and inspection_type like 'Cycle Inspection%'"
    if a.boro:
        where += " and boro='" + a.boro.title().replace("'", "") + "'"
    visits = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in get(where):
        visits[r["camis"]][r["inspection_date"][:10]].append(r)
    rows = []
    for camis, days in visits.items():
        day = max(days)
        last = days[day]
        r, score = last[0], max(int(x.get("score") or 0) for x in last)
        if not r["inspection_type"].endswith("Initial Inspection") or score < 14:      # 13 or less = an A on the spot, nothing pending
            continue
        codes = {x.get("violation_code") for x in last}
        found = sorted((FIX[c] for c in FIX if c in codes), key=lambda f: f[0] != a.problem)     # what the user fixes goes first
        if a.problem != "all" and a.problem not in {k for k, _ in found}:
            continue
        rows.append({"company": r.get("dba", "").title(), "phone": re.sub(r"\D", "", r.get("phone", "")), "score": score,
                     "written_up_for": "; ".join(t for _, t in found), "first_inspection": day, "days_ago": (today - dt.date.fromisoformat(day)).days,
                     "cuisine": r.get("cuisine_description", ""), "address": f"{r.get('building', '')} {r.get('street', '').title()}".strip(),
                     "city": r.get("boro", ""), "zip": r.get("zipcode", ""), "camis": camis})
    chains = collections.Counter(r["company"] for r in rows)
    rows.sort(key=lambda r: (-r["score"], r["days_ago"], r["camis"]))
    path = a.out or f"nyc-second-inspection-{a.problem}-{today.isoformat()}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]) if rows else ["company"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows):,} restaurants waiting for their second inspection -> {path} | {sum(bool(r['phone']) for r in rows):,} with a phone, "
          f"{sum(r['score'] >= 28 for r in rows):,} scored 28+ (C territory), {sum(n > 2 for n in chains.values())} chains", file=sys.stderr)


if __name__ == "__main__":
    main()
