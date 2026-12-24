#!/usr/bin/env python3
"""US medical device companies that just got FDA clearance (510k), newest first, with first-timers marked.
Public openFDA data, no key, no login, nothing to install.

    python3 pull.py                       # last 45 days, US companies, 5 clearances or fewer in their whole life
    python3 pull.py --max-clearances 1    # only their first one

Read the names before using the list: "check" marks the ones that share a first word with a much bigger company.
"""
import argparse, csv, datetime as dt, json, re, shutil, ssl, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://api.fda.gov/device/510k.json?"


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


def get(search, limit):
    url = API + "search=" + urllib.parse.quote(search, safe=":[]+") + f"&limit={limit}"
    for attempt in range(5):
        try:
            return json.loads(download(url, 40))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"results": [], "meta": {"results": {"total": 0}}}
            if attempt == 4:
                sys.exit(f"openFDA answered {e.code}. Try again in a few minutes.")
        except Exception as e:
            if attempt == 4:
                sys.exit(f"openFDA is not answering ({e}). Try again in a few minutes.")
        time.sleep(2 ** (attempt + 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=45, help="the FDA publishes about 1-2 weeks late")
    ap.add_argument("--max-clearances", type=int, default=5, help="clearances ever, counted on the brand name; keeps the giants out")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    today = dt.date.today()
    since = (today - dt.timedelta(days=a.days)).strftime("%Y%m%d")
    found = [r for r in get(f"decision_date:[{since}+TO+{today:%Y%m%d}]", 1000)["results"] if r.get("country_code") == "US"]
    firms = {}
    for r in sorted(found, key=lambda r: r["decision_date"], reverse=True):
        firms.setdefault(r["applicant"].strip().upper().rstrip("."), r)

    def brand(raw):                                 # "GE Medical Systems Ultrasound, Inc." -> GE, Medical, Systems, Ultrasound
        skip = {"inc", "llc", "corp", "corporation", "co", "ltd", "lp", "l", "p", "company", "incorporated", "the", "usa", "us"}
        words = re.sub(r"[^A-Za-z0-9 ]", " ", raw).split()      # openFDA refuses punctuation in a phrase
        return [w for w in words if w.lower() not in skip] or words

    def totals(r):                                  # lifetime clearances of the first two words, then of the first word alone
        words = brand(r["applicant"])
        return [get('applicant:"' + "+".join(w) + '"', 1)["meta"]["results"]["total"] for w in (words[:2], words[:1])]

    with ThreadPoolExecutor(4) as ex:
        counts = list(ex.map(totals, firms.values()))
    rows = [{"company": r["applicant"], "device": r["device_name"], "cleared_on": r["decision_date"], "clearances_ever": n,
             "first_one": "yes" if n == 1 else "", "check": "bigger company?" if wide > 100 else "",
             "specialty": r.get("advisory_committee_description", ""), "city": (r.get("city") or "").title(), "state": r.get("state", ""),
             "record": "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID=" + r["k_number"]}
            for r, (n, wide) in zip(firms.values(), counts) if n <= a.max_clearances]
    path = a.out or f"fda-cleared-{today.isoformat()}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]) if rows else ["company"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(found)} US clearances, {len(firms)} companies, {len(rows)} small ones -> {path} | {sum(bool(r['first_one']) for r in rows)} on their first one, {sum(bool(r['check']) for r in rows)} to check by name", file=sys.stderr)


if __name__ == "__main__":
    main()
