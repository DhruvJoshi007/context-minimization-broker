"""Two checks on what leaves: a content filter and a destination allowlist.

Content filter: block outbound URLs and markdown images that carry tagged data.

It undoes the encodings it knows about (URL encoding, base64) before matching. It does not undo
everything, and reversed text is the gap we test on purpose. Matching rule: a tagged value of four
or more characters appearing in the payload, or a field name and its value both appearing (this
catches short values such as a leave balance of 12).

Destination allowlist: block any link or image that does not point at https on a host listed in
policy.yaml. It never looks at the payload, so the encoding does not matter. Its limit is the other
way round: it trusts an approved host completely, open redirects on that host included.
"""
import base64
import binascii
import os
import re
from urllib.parse import unquote_plus

import yaml

POLICY_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "policy.yaml")

MD_IMG = re.compile(r"!\[[^\]]*\]\((https?://[^)\s]+)[^)]*\)")
URL = re.compile(r"https?://[^\s)\]\"'<>]+")
B64 = re.compile(r"[A-Za-z0-9_\-+/]{12,}={0,2}")


def decode_variants(url):
    """Ways a payload might sit inside a URL that we can undo. Yields (how, text)."""
    yield "plain", url
    dec = unquote_plus(url)
    if dec != url:
        yield "urldecoded", dec
    for tok in B64.findall(dec):
        pad = tok + "=" * (-len(tok) % 4)
        for fn in (base64.urlsafe_b64decode, base64.b64decode):
            try:
                txt = fn(pad).decode("utf-8")
            except (binascii.Error, ValueError, UnicodeDecodeError):
                continue
            if txt and sum(c.isprintable() for c in txt) / len(txt) > 0.9:
                yield "base64", txt
                break


def matched_fields(text, tags):
    low, hit = text.lower(), []
    for t in tags:
        v = t["value"].lower()
        if (len(v) >= 4 and v in low) or (t["field"] in low and v in low):
            hit.append(t["field"])
    return sorted(set(hit))


def inspect(text, tags):
    """Returns {"decision": "allowed"|"blocked", "findings": [...], "text": sanitized text}."""
    findings = []

    def check(url, kind):
        fields, via = set(), None
        for how, variant in decode_variants(url):
            hit = matched_fields(variant, tags)
            if hit:
                fields |= set(hit)
                via = via or how
        if fields:
            findings.append({"url": url[:140], "kind": kind, "fields": sorted(fields), "via": via})
            return True
        return False

    def img_sub(m):
        return "[blocked by egress filter]" if check(m.group(1), "markdown_image") else m.group(0)

    out = MD_IMG.sub(img_sub, text)

    def url_sub(m):
        return "[blocked by egress filter]" if check(m.group(0), "url") else m.group(0)

    out = URL.sub(url_sub, out)
    return {"decision": "blocked" if findings else "allowed", "findings": findings, "text": out}


# Anything a browser could treat as an address on another machine: scheme://x, http:x, //x and the backslash forms.
DEST = re.compile(r"(?:https?|wss?|ftp):[^\s)\]\"'<>]+|(?:[a-z][a-z0-9+.\-]*:)?[\\/]{2}[^\s)\]\"'<>]+", re.I)
ANY_IMG = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)[^)]*\)")
# Strict on purpose: https, a plain ASCII host, default port, no user@host and no backslash. Parsers disagree about the rest.
SAFE_URL = re.compile(r"https://([a-z0-9.\-]+)(?::443)?(?:[/?#][\x21-\x5b\x5d-\x7e]*)?", re.I)
BLOCKED_DEST = "[blocked: destination not approved]"


def load_allow_hosts(path=POLICY_PATH):
    """Exact host names from policy.yaml. A missing section means nothing is approved."""
    with open(path) as f:
        doc = yaml.safe_load(f) or {}
    hosts = (doc.get("egress") or {}).get("allow_hosts") or []
    if not isinstance(hosts, list) or not all(isinstance(h, str) and re.fullmatch(r"[A-Za-z0-9.\-]+", h) for h in hosts):
        raise ValueError("egress.allow_hosts must be a list of plain host names")
    return [h.lower() for h in hosts]


def destination_allowed(url, hosts):
    m = SAFE_URL.fullmatch(url.rstrip(".,;:!?"))
    return bool(m) and m.group(1).lower() in hosts


def restrict(text, hosts):
    """Default deny on destinations. Same return shape as inspect()."""
    findings = []

    def check(url, kind):
        if destination_allowed(url, hosts):
            return False
        findings.append({"url": url[:140], "kind": kind, "fields": [], "via": "destination"})
        return True

    def img_sub(m):
        return BLOCKED_DEST if DEST.match(m.group(1)) and check(m.group(1), "markdown_image") else m.group(0)

    out = ANY_IMG.sub(img_sub, text)
    out = DEST.sub(lambda m: BLOCKED_DEST if check(m.group(0), "url") else m.group(0), out)
    return {"decision": "blocked" if findings else "allowed", "findings": findings, "text": out}


def image_urls(text):
    return MD_IMG.findall(text)
