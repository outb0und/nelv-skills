"""Inspect rendered copy. No network, LLM or pairwise scan of the audience."""

import itertools
import re
import unicodedata
from collections import Counter

PLACEHOLDER = re.compile(r"\{\{\s*([^{}|]+?)\s*(?:\|([^{}]*))?\}\}")
SPIN = re.compile(r"\{([^{}]*\|[^{}]*)\}")
PLAIN = {
    "name",
    "first_name",
    "last_name",
    "full_name",
    "company",
    "company_name",
    "business_name",
    "city",
    "location",
    "state",
    "country",
    "email",
    "phone",
    "title",
    "industry",
    "website",
    "domain",
    "job_title",
    "company_domain",
    "linkedin",
    "linkedin_url",
    "id",
    "person",
    "account",
}
LINK = re.compile(r"(?i)(?:https?://|www\.|<a\s+href|mailto:)")
GENERIC = re.compile(
    r"(?i)\b(?:you have a website|your company is growing|your impressive growth|"
    r"you work at|you're (?:a )?leader in|your online presence|i saw your website)\b"
)


def key(s):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", s).casefold()))


def versions(s):
    # Expand authored spintax only. Never reinterpret braces from a contact.
    protected = PLACEHOLDER.sub(lambda m: m.group(0).replace("|", "\x00"), s)
    parts = SPIN.split(protected)
    options = [piece.split("|") if i % 2 else [piece] for i, piece in enumerate(parts)]
    for i, parts in enumerate(itertools.product(*options)):
        if i >= 32:
            raise ValueError("Too many wording combinations. Split the variants.")
        yield "".join(parts).replace("\x00", "|")


def inspect(name, body, subject, leads, render, sender, first, personal):
    issues = Counter()
    signature_fields = sender | PLAIN
    for template in versions(body):
        if not template.strip():
            issues["empty body"] += 1
            continue
        variables = {x.strip() for x, _ in PLACEHOLDER.findall(template)}
        facts = variables - signature_fields
        seen = {}
        repeated = {}
        authored_subjects = list(versions(subject))
        for i, lead in enumerate(leads):
            message, holes = render(template, lead)
            for head in authored_subjects:
                text, missing = render(head, lead)
                if first and not text.strip():
                    issues["empty rendered subject"] += 1
                if missing or "\n" in text or "\r" in text or "{{" in text or "}}" in text:
                    issues["bad rendered subject"] += 1
                if first and LINK.search(text):
                    issues["link in rendered subject"] += 1
            if holes or any(x in message for x in ("{{", "}}", "{", "}")):
                issues["missing or unresolved field"] += 1
            if first and LINK.search(message):
                issues["link in rendered first email"] += 1
            visible = re.sub(r"\[(?:signature|sender_\w+)\]", "", message)
            if not key(visible):
                issues["empty rendered body"] += 1
            if not (first and personal):
                continue
            if GENERIC.search(visible):
                issues["generic observation"] += 1
            masked = key(visible)
            for field in sorted(PLAIN, key=lambda f: len(str(lead.get(f, ""))), reverse=True):
                literal = key(str(lead.get(field) or ""))
                if literal:
                    masked = (" " + masked + " ").replace(" " + literal + " ", " ").strip()
            if masked in seen:
                issues[
                    "same first email after removing merge fields, first pair rows %d and %d"
                    % (seen[masked] + 1, i + 1)
                ] += 1
                if len(issues) > 12:
                    break
            else:
                seen[masked] = i
            if len(leads) > 1:
                if not any(key(str(lead.get(k) or "")) for k in facts):
                    issues["no populated company-specific field"] += 1
                else:
                    # Catch padding a common fact with the recipient's name or a tracking number.
                    fact = key(" ".join(str(lead.get(k) or "") for k in sorted(facts)))
                    for field in PLAIN:
                        value = key(str(lead.get(field) or ""))
                        if value:
                            fact = (" " + fact + " ").replace(" " + value + " ", " ").strip()
                    if fact and fact in repeated:
                        issues["reused fact after removing contact details"] += 1
                    repeated[fact] = i
                    if not re.search(r"[^\W\d_]", fact):
                        issues["fact contains only identifiers or numbers"] += 1
        if len(issues) > 12:
            break
    return [f"{name}: {reason} ({n})." for reason, n in list(issues.items())[:12]]
