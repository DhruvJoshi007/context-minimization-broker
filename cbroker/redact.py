"""Keeps API keys out of error messages, replies and saved runs."""
import os
import re

KEY_VARS = ("GEMINI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "GROQ_API_KEY", "OPENAI_API_KEY")
SHAPES = re.compile(r"AIza[\w\-]{30,}|AQ\.[\w\-]{30,}|sk-[\w\-]{20,}|gsk_[A-Za-z0-9]{20,}")


def redact(text):
    out = str(text)
    for name in KEY_VARS:
        v = os.environ.get(name, "")
        for form in {v, v.strip()}:
            if len(form) >= 8:
                out = out.replace(form, "[key hidden]")
    return SHAPES.sub("[key hidden]", out)


def redact_all(x):
    """The same, through nested lists and dicts."""
    if isinstance(x, str):
        return redact(x)
    if isinstance(x, dict):
        return {k: redact_all(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [redact_all(v) for v in x]
    return x
