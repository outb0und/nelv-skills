#!/usr/bin/env python3
"""Every owner-run medical practice that registered in the US last week, with the owner's name and phone.
Public NPI registry (CMS), no key, no login, nothing to install.

    python3 pull.py                                  # last week's file, every type
    python3 pull.py --type therapy --states TX,FL    # one niche, two states
    python3 pull.py --list-types

Source: https://download.cms.gov/nppes/NPI_Files.html (weekly update, published every Monday).
"""
import argparse, collections, csv, datetime as dt, io, re, shutil, ssl, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zipfile

PAGE = "https://download.cms.gov/nppes/NPI_Files.html"
TYPES = {"therapy": r"^(10[1346]|261QM0801|2084|363LP0808|251S)", "dental": r"^(122300|1223|261QD)", "home-care": r"^(251E|253Z|251J|3747)",
         "physical-therapy": r"^(2251|225X|261QP2000)", "chiropractic": r"^111N", "clinic": r"^(207|208|261QP2300|261QU|363)",
         "medical-transport": r"^343", "pharmacy": r"^3336", "equipment": r"^332"}
OWNER = r"\b(OWNER|FOUNDER|PRESIDENT|CEO|CHIEF EXEC\w*|MEMBER|PRINCIPAL|PROPRIETOR|MANAGER)\b"
NOT_OWNER = r"VICE|\b[SEA]?VP\b|OFFICE MAN|PRACTICE MAN|BILLING|CREDENTIAL|ENROLL|REVENUE|ACCOUNT|FINANC|LEGAL|PROGRAM"
US = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())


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


def get(url):
    for attempt in range(4):
        try:
            return download(url, 120)
        except Exception as e:
            if attempt == 3:
                sys.exit(f"The CMS download page is not answering ({e}). Try again in a few minutes.")
            time.sleep(3 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--type", default="", help="comma-separated, see --list-types (default: all)")
    ap.add_argument("--states", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--list-types", action="store_true")
    a = ap.parse_args()
    if a.list_types:
        return print("\n".join(TYPES))
    want = [t.strip() for t in a.type.split(",") if t.strip()]
    if any(t not in TYPES for t in want):
        sys.exit("Unknown type. Pick from: " + ", ".join(TYPES))
    links = re.findall(r"""href=["']([^"']+_(\d{6})_(\d{6})_Weekly[^"']*\.zip)""", get(PAGE).decode("utf8", "ignore"), re.I)
    if not links:
        sys.exit("No weekly file on the CMS page right now: " + PAGE)
    link, start, end = max(links, key=lambda l: l[2][4:] + l[2][:4])
    lo, hi = (dt.datetime.strptime(d, "%m%d%y").date() for d in (start, end))
    print(f"downloading the week of {lo} to {hi}", file=sys.stderr)
    z = zipfile.ZipFile(io.BytesIO(get(urllib.parse.urljoin(PAGE, link))))
    member = next(n for n in z.namelist() if n.lower().startswith("npidata") and "header" not in n.lower())
    states, rows = {s.strip().upper() for s in a.states.split(",") if s.strip()}, []
    for r in csv.DictReader(io.TextIOWrapper(z.open(member), "utf8")):
        try:
            day = dt.datetime.strptime(r["Provider Enumeration Date"], "%m/%d/%Y").date()
        except ValueError:
            continue
        title, code = r["Authorized Official Title or Position"].upper(), r["Healthcare Provider Taxonomy Code_1"]
        kind = next((k for k, rx in TYPES.items() if re.match(rx, code)), "other")
        if (r["Entity Type Code"] != "2" or not lo <= day <= hi or r["Is Organization Subpart"] == "Y" or not re.search(OWNER, title)
                or re.search(NOT_OWNER, title) or r["Provider Business Practice Location Address State Name"] not in US or (want and kind not in want)
                or (states and r["Provider Business Practice Location Address State Name"] not in states)):
            continue
        rows.append({"company": r["Provider Organization Name (Legal Business Name)"].title(), "first_name": r["Authorized Official First Name"].title(),
                     "last_name": r["Authorized Official Last Name"].title(), "title": title.title(), "credential": r["Authorized Official Credential Text"],
                     "phone": r["Authorized Official Telephone Number"], "practice_phone": r["Provider Business Practice Location Address Telephone Number"],
                     "type": kind, "city": r["Provider Business Practice Location Address City Name"].title(),
                     "state": r["Provider Business Practice Location Address State Name"], "registered_on": day.isoformat(),
                     "npi": r["NPI"], "check": "https://npiregistry.cms.hhs.gov/provider-view/" + r["NPI"]})
    same = collections.Counter(r["phone"] for r in rows)
    rows = [r for r in rows if same[r["phone"]] <= 2]            # one phone on many new companies = a chain or a filing service
    rows.sort(key=lambda r: (r["registered_on"], r["state"]), reverse=True)
    path = a.out or f"new-clinics-{hi.isoformat()}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]) if rows else ["company"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows):,} owner-run practices -> {path} | " + ", ".join(f"{k} {n}" for k, n in collections.Counter(r["type"] for r in rows).most_common()), file=sys.stderr)


if __name__ == "__main__":
    main()
