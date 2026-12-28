"""Read bounded public primary sources. Verify exact evidence separately from fit."""

import datetime as dt
import http.client
import ipaddress
import os
import re
import socket
import ssl
import subprocess
import sys
import unicodedata
from html.parser import HTMLParser
from urllib.parse import urlsplit, urlunsplit

import identity

LIMIT = 8_000_000


def trust_context():
    ctx = ssl.create_default_context()
    # Framework Python on macOS may ship without a CA file. Keep any explicit operator policy.
    if (
        sys.platform == "darwin"
        and not ctx.cert_store_stats()["x509_ca"]
        and not os.getenv("SSL_CERT_FILE")
        and not os.getenv("SSL_CERT_DIR")
        and not ssl.get_default_verify_paths().capath
        and os.path.isfile("/etc/ssl/cert.pem")
    ):
        ctx.load_verify_locations(cafile="/etc/ssl/cert.pem")
    return ctx


def canonical(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "template", "noscript"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template", "noscript"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def public_url(url, hosts):
    if not isinstance(url, str) or len(url) > 2048 or any(ord(x) <= 32 or x == "\\" for x in url):
        raise ValueError("bad_url")
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username is not None or p.port not in (443, None):
        raise ValueError("use_public_https")
    if p.hostname not in hosts or not identity.domain(p.hostname):
        raise ValueError("source_outside_approved_hosts")
    return p


def addresses(host):
    addrs = [a[4][0] for a in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
    for addr in addrs:
        ip = ipaddress.ip_address(addr)
        if not ip.is_global or ip.is_multicast or getattr(ip, "ipv4_mapped", None):
            raise ValueError("non_public_address")
    if not addrs:
        raise ValueError("no_public_address")
    return addrs


def fetch(url, hosts):
    p = public_url(url, hosts)
    host = p.hostname
    ips = addresses(host)
    # Pin the validated address and still verify the certificate against the host.
    conn = http.client.HTTPSConnection(host, timeout=12, context=trust_context())
    conn._create_connection = lambda addr, *args, **kw: socket.create_connection(
        (ips[0], 443), timeout=12
    )
    try:
        conn.request(
            "GET",
            urlunsplit(("", "", p.path or "/", p.query, "")),
            headers={"User-Agent": "NelvEvidence/1.0", "Accept-Encoding": "identity"},
        )
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError("source_http_" + str(res.status))
        mime = res.headers.get_content_type()
        data = res.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("oversize_source")
        if mime == "application/pdf":
            import tempfile

            with tempfile.TemporaryFile() as out:
                subprocess.run(
                    ["pdftotext", "-f", "1", "-l", "60", "-", "-"],
                    input=data,
                    stdout=out,
                    stderr=subprocess.DEVNULL,
                    timeout=15,
                    check=True,
                )
                out.seek(0)
                return out.read(LIMIT).decode("utf-8", "replace")
        if mime not in ("text/html", "text/plain", "application/xhtml+xml"):
            raise ValueError("unsupported_source")
        body = data.decode(res.headers.get_content_charset() or "utf-8", "replace")
        if mime == "text/plain":
            return body
        page = Page()
        page.feed(body)
        page.close()
        return " ".join(page.parts)
    finally:
        conn.close()


def terms(text, phrases):
    return [s for s in phrases if re.search(r"(?<!\w)" + re.escape(canonical(s)) + r"(?!\w)", text)]


def verify(candidate, policy, cache, loader=fetch):
    """A verified quote proves its presence, never authority, urgency or consent."""
    try:
        url = candidate["url"]
        hosts = policy["hosts"]
        public_url(url, hosts)
        company = canonical(candidate["company"])
        quote = canonical(candidate["quote"])
        role = canonical(candidate["buyer_role"])
        if len(company) < 2 or len(quote) < 24 or len(quote) > 700:
            return None, "thin_evidence"
        if len(role) < 4 or role in {
            "hypothesis",
            "unknown",
            "unverified",
            "n/a",
            "decision maker",
            "buyer",
            "tbd",
        }:
            return None, "missing_role"
        date = dt.date.fromisoformat(candidate["observed_on"])
        today = dt.datetime.now(dt.timezone.utc).date()
        if not 0 <= (today - date).days <= policy.get("max_age_days", 30):
            return None, "stale_observation"
        if url not in cache:
            cache[url] = None
            cache[url] = canonical(loader(url, hosts))
        doc = cache[url]
        if not doc or quote not in doc:
            return None, "quote_absent"
        # Require the company and quote to occur together, not just anywhere on a long page.
        if not any(
            company in doc[max(0, m.start() - 1200) : m.end() + 1200]
            for m in re.finditer(re.escape(quote), doc)
        ):
            return None, "company_not_near_quote"
        site = identity.domain(candidate.get("website"))
        if not site:
            return None, "missing_company_domain"
        publisher = identity.domain(url)
        if site != publisher and not re.search(
            r"(?<![\w.-])(?:www\.)?" + re.escape(site) + r"(?![\w.-])", doc
        ):
            if policy.get("company_domains", {}).get(company) != site:
                return None, "unverified_company_domain"
        hit = terms(quote, policy["include"])
        excluded = terms(quote, policy.get("exclude", []))
        negative = re.search(r"\b(no|never|not|formerly|ceased|closed|sold)\b", quote)
        fit = "no" if excluded else "yes" if hit and not negative else "unknown"
        return dict(
            account=site,
            website=site,
            company=candidate["company"],
            evidence=candidate["quote"],
            date=candidate["observed_on"],
            url=url,
            rule=policy["rule"],
            fit=fit,
            matched=hit,
            exclusions=excluded,
            document_sha256=identity.digest(doc),
            buyer_role=candidate["buyer_role"],
            uncertainty=candidate["uncertainty"],
            review_required=True,
        ), None
    except (
        ValueError,
        KeyError,
        AttributeError,
        TypeError,
        LookupError,
        UnicodeError,
        OSError,
        subprocess.SubprocessError,
        http.client.HTTPException,
    ) as exc:
        return None, "source_unverified_" + type(exc).__name__
