"""Builds assets/walkthrough.vtt and a plain transcript from the SCENES list in render.html, so captions and video cannot drift apart."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "render.html"), encoding="utf-8").read()
block = re.search(r"const SCENES = \[(.*?)\n\];", src, re.S).group(1)
scenes = []
for m in re.finditer(r"\[(null|'[^']*'),\s*'((?:[^'\\]|\\.)*)',\s*([\d.]+)\]", block):
    text = m.group(2).replace("\\u2019", "’").replace("\\u201c", "“").replace("\\u201d", "”")
    scenes.append((text, float(m.group(3))))


def ts(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


t, out = 0.0, ["WEBVTT", ""]
for i, (text, dur) in enumerate(scenes, 1):
    out += [str(i), f"{ts(t)} --> {ts(t + dur)}", text, ""]
    t += dur
open(os.path.join(HERE, "..", "assets", "walkthrough.vtt"), "w", encoding="utf-8").write("\n".join(out))
json.dump([{"t": round(sum(d for _, d in scenes[:i]), 1), "text": s} for i, (s, _) in enumerate(scenes)],
          open(os.path.join(HERE, "transcript.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(scenes), "cues,", round(t, 1), "s")
