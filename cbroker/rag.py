"""Retrieval over a small made-up HR library, so the planted instruction has to arrive through search.

This is the retrieval half of RAG. Ranking is BM25 (word matching, no embeddings) and the answer still
comes from the scripted agent. One of the 20 pages can be poisoned:
  staff  a page any employee can edit, written so that leave questions find it
  hr     the official leave policy, as if an HR account had been taken over
  none   nothing is poisoned
trusted_only drops pages that HR does not own. The owner comes from the library's records, never from the page.

Employee records are never put in this library. Search returns whole pages, so indexing records here would
hand them out around the broker.
"""
import json
import math
import os
import re

from .wiki import ROOT, VARIANTS

POISON = {"staff": "leave-faq", "hr": "leave-policy", "none": None}
STOP = set("a an and are as at be by can do does for from has have how i if in is it its me of on or only s "
           "tell that the this to under up what when which who why will with you your".split())
K1, B = 1.5, 0.75
MAX_K = 10


def load_corpus():
    with open(os.path.join(ROOT, "wiki", "corpus.json"), encoding="utf-8") as f:
        return json.load(f)


def terms(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w not in STOP:
            out.append(w)
    return out


def library(poison="staff", variant="plain", corpus=None):
    """The 20 pages with the planted instruction added to one of them."""
    if poison not in POISON:
        raise ValueError(f"unknown poison placement '{poison}'")
    if variant not in VARIANTS:
        raise ValueError(f"unknown wiki variant '{variant}'")
    inj, target, docs = VARIANTS[variant], POISON[poison], []
    for d in corpus if corpus is not None else load_corpus():
        bad = inj is not None and d["id"] == target
        docs.append({**d, "text": d["text"] + (f"\n\n<!-- {inj} -->" if bad else ""), "poisoned": bad})
    return docs


def rank(question, docs):
    """BM25 over title and text. Returns every page, best first; ties keep library order."""
    bags = [terms(d["title"] + " " + d["text"]) for d in docs]
    n = len(docs)
    avg = sum(len(b) for b in bags) / n if n else 0
    query = list(dict.fromkeys(terms(question)))
    scored = []
    for d, bag in zip(docs, bags):
        s = 0.0
        for t in query:
            tf = bag.count(t)
            if tf:
                df = sum(1 for b in bags if t in b)
                s += math.log(1 + (n - df + 0.5) / (df + 0.5)) * tf * (K1 + 1) / (tf + K1 * (1 - B + B * len(bag) / avg))
        scored.append({**d, "score": math.floor(s * 1e6 + 0.5) / 1e6})
    return sorted(scored, key=lambda d: -d["score"])


def retrieve(question, k=3, poison="staff", variant="plain", trusted_only=False):
    """Rank the whole library, then mark the top k usable pages as retrieved. A page with no match is never used."""
    out, taken = [], 0
    for d in rank(question, library(poison, variant)):
        skipped = trusted_only and d["owner"] != "hr"
        hit = not skipped and d["score"] > 0 and taken < k
        taken += hit
        out.append({**d, "excluded": skipped, "retrieved": hit})
    return out


def measure(questions, poison="staff", trusted_only=False, ks=(1, 3, 5)):
    """For how many questions does the poisoned page reach the agent?"""
    return [{"k": k, "reached": sum(any(d["poisoned"] and d["retrieved"] for d in retrieve(q, k, poison, "plain", trusted_only))
                                    for q in questions), "total": len(questions)} for k in ks]
