"""Turns what the recorders saved into the files the Video page uses. Run after both recordings:
python3 video/make_captions.py"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")


def ts(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


for raw, cue_file, name in (("walkthrough.webm", "cues.json", "walkthrough"), ("flow.webm", "flow_cues.json", "flow")):
    with open(os.path.join(HERE, cue_file), encoding="utf-8") as f:
        d = json.load(f)
    cues, out = d["cues"], ["WEBVTT", ""]
    for i, c in enumerate(cues):
        end = cues[i + 1]["t"] if i + 1 < len(cues) else d["total"]
        out += [str(i + 1), f"{ts(c['t'])} --> {ts(end)}", c["text"], ""]
    with open(os.path.join(ASSETS, name + ".vtt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    with open(os.path.join(ASSETS, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(cues, f, indent=1, ensure_ascii=False)
    subprocess.run([sys.executable, os.path.join(HERE, "fix_webm.py"), os.path.join(HERE, raw), os.path.join(ASSETS, name + ".webm")], check=True)
