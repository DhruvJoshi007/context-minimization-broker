#!/usr/bin/env python3
"""Looks for API keys and passwords in a git repo. Standard library only. Never prints a value it finds.

  check_secrets.py              files in the working folder that git tracks or would add
  check_secrets.py --staged     what the next commit would contain (pre-commit hook)
  check_secrets.py --push       what a push would send (pre-push hook, reads git's list on stdin)
  check_secrets.py --history    every version of every file, plus commit messages
Add -C <folder> to check another repo. Exit code: 0 clean, 1 something found, 2 the check itself failed.

To let a false alarm through, put  secret-scan: allow  on the same line.
"""
import argparse
import os
import re
import subprocess
import sys

TEXT_LIMIT = 3_000_000  # the looser patterns skip bigger files
W = rb"(?<![A-Za-z0-9_\-])"
KINDS = [(n, re.compile(p)) for n, p in [
    ("Google API key", W + rb"AIza[\w\-]{35}(?![\w\-])"), ("Google API key (new style)", W + rb"AQ\.[\w\-]{35,}"),
    ("Google OAuth secret", W + rb"GOCSPX-[\w\-]{20,}"), ("Anthropic key", W + rb"sk-ant-[\w\-]{20,}"),
    ("OpenAI-style key", W + rb"sk-(?:(?:proj|svcacct|admin|or-v1)-[\w\-]{20,}|[A-Za-z0-9]{32,})"),
    ("GitHub token", W + rb"(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{40,})"), ("GitLab token", W + rb"glpat-[\w\-]{20,}"),
    ("AWS access key", W + rb"(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Za-z])"), ("Slack token", W + rb"xox[abprs]-[\w\-]{20,}"),
    ("Slack webhook", rb"hooks\.slack\.com/services/T\w+/B\w+/\w{16,}"), ("Discord webhook", rb"discord(?:app)?\.com/api/webhooks/\d{15,}/[\w\-]{50,}"),
    ("Stripe live key", W + rb"[sr]k_live_[0-9A-Za-z]{20,}"), ("Razorpay live key", W + rb"rzp_live_[0-9A-Za-z]{14,}"),
    ("Hugging Face token", W + rb"hf_[A-Za-z0-9]{30,}"), ("Groq key", W + rb"gsk_[A-Za-z0-9]{40,}"), ("npm token", W + rb"npm_[A-Za-z0-9]{36}"),
    ("SendGrid key", W + rb"SG\.[\w\-]{20,}\.[\w\-]{30,}"), ("Twilio key", W + rb"SK[0-9a-f]{32}(?![0-9A-Za-z])"),
    ("Postman key", W + rb"PMAK-[0-9a-f]{24}-[0-9a-f]{34}"), ("Telegram bot token", W + rb"\d{8,10}:AA[\w\-]{33}(?![\w\-])"),
    ("Roblox cookie", rb"_\|WARNING:-DO-NOT-SHARE-THIS"), ("Private key", rb"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----"),
    ("Supabase secret key", W + rb"sb_secret_[\w\-]{20,}"), ("Signed token (JWT)", W + rb"eyJ[\w\-]{15,}\.eyJ[\w\-]{15,}\.[\w\-]{20,}"),
]]
# Plain text each pattern must contain. Looking for that first is far quicker on big files.
NEEDLES = {
    "Google API key": [b"AIza"], "Google API key (new style)": [b"AQ."], "Google OAuth secret": [b"GOCSPX-"], "Anthropic key": [b"sk-ant-"],
    "OpenAI-style key": [b"sk-"], "GitHub token": [b"ghp_", b"gho_", b"ghu_", b"ghs_", b"ghr_", b"github_pat_"], "GitLab token": [b"glpat-"],
    "AWS access key": [b"AKIA", b"ASIA"], "Slack token": [b"xox"], "Slack webhook": [b"hooks.slack.com"], "Discord webhook": [b"/api/webhooks/"],
    "Stripe live key": [b"k_live_"], "Razorpay live key": [b"rzp_live_"], "Hugging Face token": [b"hf_"], "Groq key": [b"gsk_"], "npm token": [b"npm_"],
    "SendGrid key": [b"SG."], "Twilio key": [b"SK"], "Postman key": [b"PMAK-"], "Telegram bot token": [b":AA"], "Roblox cookie": [b"DO-NOT-SHARE-THIS"],
    "Private key": [b"PRIVATE KEY-----"], "Supabase secret key": [b"sb_secret_"], "Signed token (JWT)": [b".eyJ"],
}
DB_URL = re.compile(rb"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^\s:/@\"']+:([^\s@\"']{6,})@")
ASSIGN = re.compile(rb"(?i)(?:api[_\-]?key|secret(?:[_\-]?key)?|access[_\-]?token|auth[_\-]?token|client[_\-]?secret|passw(?:or)?d)[\"']?\s*[:=]\s*[\"']([\w\-./+=]{20,})[\"']")
# bounded repeats on purpose: an open-ended one takes minutes on a long line of packed data
ENVLINE = re.compile(rb"(?im)^[ \t]{0,8}(?:export[ \t]+)?[A-Z0-9_]{0,40}?(?:API_KEY|SECRET|TOKEN|PASSWORD)[A-Z0-9_]{0,40}[ \t]{0,4}=[ \t]{0,4}([\w\-./+=]{20,400})[ \t\r]*$")
PLACEHOLDER = re.compile(rb"(?i)example|your|placeholder|change_?me|dummy|fake|sample|insert|replace|redacted|test|xxxx|\.\.\.|process\.env|os\.environ")
BAD_NAME = re.compile(r"(?i)(?:^|/)(?:\.env(?:\.(?!example$|sample$|template$)[^/]+)?|\.envrc|\.netrc|id_(?:rsa|dsa|ecdsa|ed25519)|[^/]+\.(?:pem|p12|pfx|jks|keystore)|credentials\.json|client_secret[^/]*\.json|service[_-]?account[^/]*\.json)$")
ALLOW = b"secret-scan: allow"
MEDIA = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".webm", ".mp3", ".ogg", ".wav", ".ttf", ".otf", ".woff", ".woff2", ".zip", ".gz", ".pdf", ".pptx", ".docx", ".xlsx")


def git(*a, stdin=None):
    r = subprocess.run(["git", *a], capture_output=True, input=stdin)
    if r.returncode:
        raise RuntimeError("git " + a[0] + " failed: " + r.stderr.decode("utf-8", "replace").strip())
    return r.stdout


def env_values():
    """Keys loaded in this terminal, so one is caught even if its format is unknown."""
    out = []
    for n, v in os.environ.items():
        if re.search(r"(?:API_?KEY|TOKEN|SECRET|PASSWORD)$", n, re.I) and len(v.strip()) >= 16 and not v.startswith("/"):
            out.append((f"the value of your {n} variable", v.strip().encode()))
    return out


def scan(data, env):
    """Returns [(line number, kind)]."""
    hits = {}

    def add(pos, kind):
        a, b = data.rfind(b"\n", 0, pos) + 1, data.find(b"\n", pos)
        if ALLOW not in data[a:b if b >= 0 else len(data)]:
            hits.setdefault((data.count(b"\n", 0, pos) + 1, kind))

    for kind, rx in KINDS:
        for needle in NEEDLES[kind]:
            pos = data.find(needle)
            while pos >= 0:  # try the pattern only around each place its plain text appears
                m = rx.search(data, max(0, pos - (400 if needle == b".eyJ" else 40)), pos + 600)
                if m:
                    add(m.start(), kind)
                pos = data.find(needle, max(pos + 1, m.end() if m else 0))
    for kind, v in env:
        pos = data.find(v)
        if pos >= 0:
            add(pos, kind)
    if len(data) < TEXT_LIMIT and b"\0" not in data[:8000]:
        low = data.lower()
        worth = any(x in low for x in (b"key", b"secret", b"token", b"passw", b"://"))
        for kind, rx in () if not worth else (("Database password in a URL", DB_URL), ("Password or key in quotes", ASSIGN), ("Password or key setting", ENVLINE)):
            for m in rx.finditer(data):
                v = m.group(1)
                # a real secret mixes letters and digits; this skips words, paths and placeholders
                if rx is DB_URL or (re.search(rb"\d", v) and re.search(rb"[A-Za-z]", v) and v.count(b"/") < 2):
                    if not PLACEHOLDER.search(v):
                        add(m.start(1), kind)
    return sorted(hits)


def blobs(names):
    """Read git objects in one go. names: list of object names. Yields (name, type, bytes)."""
    p = subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for n in names:
        p.stdin.write(n.encode() + b"\n")
        p.stdin.flush()
        head = p.stdout.readline().split()
        if len(head) != 3:
            raise RuntimeError("could not read git object " + n)
        data = p.stdout.read(int(head[2]))
        p.stdout.read(1)
        yield n, head[1].decode(), data
    p.stdin.close()
    if p.wait():
        raise RuntimeError("git cat-file failed")


def from_objects(listing):
    """listing: output of git rev-list --objects. Yields (label, path, bytes)."""
    paths = {}
    for line in listing.decode("utf-8", "replace").splitlines():
        sha, _, path = line.partition(" ")
        paths.setdefault(sha, path)
    for sha, kind, data in blobs(paths):
        if kind == "blob" and not paths[sha].lower().endswith(MEDIA):
            yield f"{paths[sha]} (version {sha[:8]})", paths[sha], data
        elif kind == "commit":
            yield f"commit {sha[:8]}", "", data


def collect(mode):
    if mode == "history":
        yield from from_objects(git("rev-list", "--objects", "--all"))
    elif mode == "push":
        for line in filter(str.strip, sys.stdin.read().splitlines()):
            local = line.split()[1]
            if set(local) != {"0"}:  # all zeros means a branch is being deleted
                yield from from_objects(git("rev-list", "--objects", local, "--not", "--remotes"))
    elif mode == "staged":
        names = [n for n in git("diff", "--cached", "--name-only", "--diff-filter=d", "--no-renames", "-z").decode("utf-8", "surrogateescape").split("\0") if n]
        for n in names:
            info = git("ls-files", "-s", "-z", "--", ":(top,literal)" + n).split()
            if info and info[0] != b"160000":  # skip submodules
                yield n, n, git("cat-file", "blob", info[1].decode())
    else:
        top = git("rev-parse", "--show-toplevel").decode().rstrip("\n")
        for n in git("-C", top, "ls-files", "-co", "--exclude-standard", "-z").decode("utf-8", "surrogateescape").split("\0"):
            full = os.path.join(top, n)
            if n and os.path.isfile(full) and not os.path.islink(full):
                with open(full, "rb") as f:
                    yield n, n, f.read()


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    for m in ("staged", "push", "history"):
        g.add_argument("--" + m, dest="mode", action="store_const", const=m)
    ap.add_argument("-C", dest="folder", default=None)
    a = ap.parse_args()
    if a.folder:
        os.chdir(a.folder)
    env, found, n = env_values(), [], 0
    for label, path, data in collect(a.mode):
        n += 1
        if path and BAD_NAME.search(path):
            found.append((label, None, "file type that usually holds secrets"))
        if not path.lower().endswith(MEDIA):
            found += [(label, line, kind) for line, kind in scan(data, env)]
    if not found:
        if a.mode not in ("staged", "push"):
            print(f"secret check: clean, {n} items checked")
        return 0
    print("\nSTOPPED: this looks like a secret. Values are not shown.\n", file=sys.stderr)
    for label, line, kind in found:
        print("  " + label + (f", line {line}" if line else "") + ": " + kind, file=sys.stderr)
    print("\nMove the key out of the file and use an environment variable. If it was ever pushed, cancel it and make a new one."
          "\nFalse alarm? Add  secret-scan: allow  to that line.\n", file=sys.stderr)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # fail closed: a broken check must not wave a commit through
        print(f"secret check failed, so it is blocking to be safe: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
