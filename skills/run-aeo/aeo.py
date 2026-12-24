#!/usr/bin/env python3
"""AEO work for one client. Python 3 only, no keys.

  python3 aeo.py lists --client "Walden Dental" --site waldendentaltx.com URL URL ...
      Opens every "best of" page, says if the client is on it, who is, and how to reach the people behind the page.
      Saves lists.json.

  python3 aeo.py leads --leads leads.csv URL URL ...
      Checks a whole list of companies against the same pages and adds: on (how many), missing (how many), missing_from
      ("clutch.co and expertise.com") and to_check (websites where only part of the name was found, never counted as missing). The CSV needs a company column and a website or domain column.
      Saves leads-checked.csv. Pages that didn't open are left out of the count.

  python3 aeo.py report --client "Walden Dental" --site waldendentaltx.com --answers answers.json [--lists lists.json] [--before old.json]
      Writes aeo-report.html, the one page the client gets every month.
      answers.json = [{"question": "...", "date": "2026-12-25", "named": ["A", "B"]}, ...]
      --done "text" and --next "text" add lines, use them as often as needed.
"""
import argparse, concurrent.futures as cf, csv, html, json, re, subprocess, sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
HOW = re.compile(r"get listed|add (your|a) (business|company|listing|product|tool)|claim (your|this|a)|submit|for (businesses|vendors|providers)|contact|editorial|advertis|about us|methodology", re.I)
END = {"inc", "llc", "llp", "ltd", "co", "corp", "company", "pllc", "pc", "pa", "the"}
ON = {"yes": "ON IT    ", "no": "NOT ON IT", "own page": "OWN PAGE ", "maybe": "MAYBE    "}


def site(u):
    h = urlparse(u if "//" in u else "https://" + u).netloc.lower().split(":")[0]
    return h[4:] if h.startswith("www.") else h


def words(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in END]


def same(a, b):
    """'Bert Roofing Inc.' and 'Bert Roofing' are one company."""
    a, b = words(a), words(b)
    if not a or not b:
        return False
    n = min(len(a), len(b))
    return a == b or (n > 1 and a[:n] == b[:n])


def fetch(u):
    try:
        r = subprocess.run(["curl", "-sL", "--proto", "=http,https", "--proto-redir", "=http,https", "--max-time", "20",
                            "--max-filesize", "8000000", "-A", UA, "-w", "\n%{http_code}", "--", u],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    body, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n")
    return body if code == "200" and len(body) > 1500 else None


class Page(HTMLParser):
    """Title, links, headings and visible text in one pass."""
    SKIP = {"script", "style", "noscript", "svg", "template"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.links, self.heads, self.text = "", [], [], []
        self.skip, self.href, self.a, self.h, self.in_title = 0, None, [], None, False

    def close_a(self):
        if self.href:
            self.links.append((self.href.strip(), " ".join(" ".join(self.a).split())))
        self.href, self.a = None, []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "title" and not self.title:
            self.in_title = True
        elif tag == "a":
            self.close_a()
            self.href = dict(attrs).get("href") or ""
        elif tag in ("h2", "h3"):
            self.h = []

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag == "title":
            self.in_title = False
        elif tag == "a":
            self.close_a()
        elif tag in ("h2", "h3") and self.h is not None:
            self.heads.append(" ".join(" ".join(self.h).split()))
            self.h = None

    def handle_data(self, d):
        if self.in_title:
            self.title += d
        elif not self.skip:
            self.text.append(d)
            if self.href is not None:
                self.a.append(d)
            if self.h is not None:
                self.h.append(d)


def read(u):
    page = fetch(u)
    if not page:
        return None
    P = Page()
    P.feed(page)
    P.close()
    P.sites = {site(h) for h, _ in P.links if h.startswith("http")}
    P.body = " " + " ".join(re.findall(r"[a-z0-9]+", " ".join(P.text).lower())) + " "
    return P


def on_page(P, client, home):
    """yes: their website is linked or the full name is there. maybe: only part of the name, or one word like Leap. no: nothing."""
    w = words(client)
    if (home and home in P.sites) or (len(w) > 1 and " " + " ".join(w) + " " in P.body):
        return "yes"
    root = re.sub(r"[^a-z0-9]", "", home.split(".")[0]) if home else ""
    part = w and " " + " ".join(w[:2]) + " " in P.body
    return "maybe" if part or (len(root) > 4 and root in P.body.replace(" ", "")) else "no"


def look(u, client, home):
    P = read(u)
    out = {"url": u, "site": site(u), "opened": bool(P), "on_it": None, "title": "", "headings": [], "contact": []}
    if not P:
        return out
    out["title"] = " ".join(P.title.split())[:120]
    out["on_it"] = "own page" if out["site"] == home else on_page(P, client, home)
    heads = [re.sub(r"^\W*\d+[.):]?\s*", "", h) for h in P.heads]
    out["headings"] = list(dict.fromkeys(h for h in heads if 2 < len(h) < 60 and "?" not in h))[:25]
    c = [h[7:].split("?")[0] for h, _ in P.links if h.startswith("mailto:") and "@" in h]
    for h, t in P.links:
        if not h.startswith(("mailto:", "tel:", "#", "javascript:")) and HOW.search(t + " " + urlparse(h).path.replace("-", " ")):
            full = urljoin(u, h)
            if site(full) == out["site"]:
                c.append(full)
    out["contact"] = list(dict.fromkeys(c))[:4]
    return out


def leads(a):
    with open(a.leads, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit("The lead file is empty")
    pick = lambda *names: next((c for n in names for c in rows[0] if c and re.sub(r"[^a-z]", "", c.lower()) == n), None)
    name, web = pick("company", "companyname", "organization", "name"), pick("website", "domain", "companywebsite", "companydomain", "url", "companyurl")
    if not name or not web:
        sys.exit("The CSV needs a company column and a website column. It has: " + ", ".join(c for c in rows[0] if c))
    urls = [u for u in dict.fromkeys(a.urls) if u.startswith(("http://", "https://"))]
    with cf.ThreadPoolExecutor(6) as ex:
        pages = [(u, P) for u, P in zip(urls, ex.map(read, urls))]
    for u, P in pages:
        print(("read      " if P else "NOT OPENED") + "  " + u)
    pages = [(u, P) for u, P in pages if P]
    if not pages:
        sys.exit("None of the pages opened, so there is nothing to compare with")
    for r in rows:
        home = site((r[web] or "").strip()) if (r[web] or "").strip() else ""
        where = {}
        for u, P in pages:
            where.setdefault(site(u), []).append("yes" if site(u) == home else on_page(P, r[name] or "", home))
        miss = [d for d, v in where.items() if set(v) == {"no"}]
        r["on"], r["missing"] = sum("yes" in v for v in where.values()), len(miss)
        r["to_check"] = ", ".join(d for d, v in where.items() if "yes" not in v and "maybe" in v)
        r["missing_from"] = " and ".join([", ".join(miss[:-1]), miss[-1]]) if len(miss) > 1 else "".join(miss)
    out = a.out or "leads-checked.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[c for c in rows[0] if c], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    n = len({site(u) for u, _ in pages})
    print("%d companies, %d on none of the %d websites, %d to check by hand. Saved in %s"
          % (len(rows), sum(r["missing"] == n for r in rows), n, sum(bool(r["to_check"]) for r in rows), out))


def lists(a):
    urls = [u for u in dict.fromkeys(a.urls) if u.startswith(("http://", "https://"))]
    if not urls:
        sys.exit("Give me the pages to open, starting with https://")
    with cf.ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(lambda u: look(u, a.client, site(a.site)), urls))
    out = a.out or "lists.json"
    with open(out, "w") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)
    for r in rows:
        print("\n%s  %s" % (ON.get(r["on_it"], "LOOK     "), r["url"]))
        if not r["opened"]:
            print("  Couldn't open it from here. Open it in the browser and look for the client by hand.")
            continue
        print("  " + r["title"])
        if r["on_it"] == "maybe":
            print("  Part of the name is on the page, without a link to their website. Open it and look.")
        if r["on_it"] == "no":
            print("  headings on the page: " + (" | ".join(r["headings"][:12]) or "none"))
            print("  how to reach them: " + (" , ".join(r["contact"]) or "nothing on this page, try the bottom of their home page"))
    n = [r["on_it"] for r in rows]
    print("\n%s: on %d, not on %d, to look at by hand %d. Saved in %s" % (a.client, n.count("yes"), n.count("no"), n.count("maybe") + n.count(None), out))


def score(path, client):
    with open(path) as f:
        data = json.load(f)
    count, hit = {}, []
    for q in data:
        names = q.get("named") or []
        hit.append(any(same(n, client) for n in names))
        seen = []
        for n in names:
            if same(n, client) or any(same(n, s) for s in seen):
                continue
            seen.append(n)
            k = next((k for k in count if same(k, n)), n)
            count[k] = count.get(k, 0) + 1
    return data, hit, sorted(count.items(), key=lambda x: -x[1])


CSS = ("body{font:16px/1.55 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;max-width:720px;margin:48px auto;padding:0 20px;color:#111}"
       "h1{font-size:28px;margin:0 0 4px}.big{font-size:20px;margin:0 0 32px}h2{font-size:18px;margin:32px 0 8px}"
       "table{border-collapse:collapse;width:100%}td,th{text-align:left;border-bottom:1px solid #ddd;padding:9px 12px 9px 0;vertical-align:top}"
       "a{color:inherit;overflow-wrap:anywhere}.s{color:#555;font-size:14px;margin-top:32px}")


def report(a):
    e = html.escape
    data, hit, top = score(a.answers, a.client)
    if not data:
        sys.exit("The answers file is empty")
    before = score(a.before, a.client)[1] if a.before else None
    rows = []
    if a.lists:
        with open(a.lists) as f:
            rows = json.load(f)
    seen = [r for r in rows if r["on_it"] in ("yes", "no")]
    table = lambda head, body: "<table><tr>%s</tr>%s</table>" % ("".join("<th>%s</th>" % h for h in head), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in body))
    B = ["<h1>%s in ChatGPT</h1>" % e(a.client),
         '<p class="big">Named in %d of %d answers%s</p>' % (sum(hit), len(hit), "" if before is None else ". Last month: %d of %d" % (sum(before), len(before))),
         "<h2>What was asked</h2>", table(["Question", "Date", "Named?"], [[e(q["question"]), e(q.get("date", "")), "Yes" if h else "No"] for q, h in zip(data, hit)])]
    if top:
        B += ["<h2>Who else it named</h2>", table(["Company", "Answers"], [[e(n), "%d of %d" % (c, len(data))] for n, c in top[:10]])]
    if rows:
        say = {"yes": "Yes", "no": "No", "own page": "Your own page"}
        B += ["<h2>Lists that rank companies like yours: on %d of %d</h2>" % (sum(r["on_it"] == "yes" for r in seen), len(seen)),
              table(["List", "On it?"], [['<a href="%s">%s</a>' % (e(r["url"], True), e(r["title"] or r["site"])), say.get(r["on_it"], "Not checked yet")] for r in rows])]
    for f, t in (("done", "Done this month"), ("next", "Next month")):
        if getattr(a, f):
            B.append("<h2>%s</h2><ul>%s</ul>" % (t, "".join("<li>%s</li>" % e(x) for x in getattr(a, f))))
    B.append('<p class="s">ChatGPT\'s answers change from day to day. Nobody can promise a place in them.</p>')
    out = a.out or "aeo-report.html"
    with open(out, "w") as f:
        f.write('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>%s in ChatGPT</title><style>%s</style></head><body>%s</body></html>' % (e(a.client), CSS, "\n".join(B)))
    print("%s was named in %d of %d answers. Page saved: %s" % (a.client, sum(hit), len(hit), out))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="do", required=True)
    q = s.add_parser("leads")
    q.add_argument("--leads", required=True)
    q.add_argument("--out")
    q.add_argument("urls", nargs="+")
    for name in ("lists", "report"):
        q = s.add_parser(name)
        q.add_argument("--client", required=True)
        q.add_argument("--site", required=True)
        q.add_argument("--out")
        if name == "lists":
            q.add_argument("urls", nargs="+")
        else:
            q.add_argument("--answers", required=True)
            for o in ("--lists", "--before"):
                q.add_argument(o)
            for o in ("--done", "--next"):
                q.add_argument(o, action="append")
    a = p.parse_args()
    {"lists": lists, "leads": leads, "report": report}[a.do](a)
