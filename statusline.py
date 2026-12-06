"""Claude Code statusLine command: saves rate limit usage for the desktop pet."""
import json
import os
import sys
import tempfile
import time

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "usage.json")

try:
    data = json.load(sys.stdin)
except Exception:
    data = {}

rl = data.get("rate_limits") or {}
snap = {"ts": time.time()}
for k in ("five_hour", "seven_day"):
    w = rl.get(k) or {}
    if w.get("used_percentage") is not None:
        snap[k] = {"pct": w["used_percentage"], "resets_at": w.get("resets_at")}

if len(snap) > 1:
    try:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(OUT))
        with os.fdopen(fd, "w") as f:
            json.dump(snap, f)
        os.replace(tmp, OUT)
    except Exception:
        pass

parts = []
if "five_hour" in snap:
    parts.append("5h: %d%%" % round(snap["five_hour"]["pct"]))
if "seven_day" in snap:
    parts.append("7d: %d%%" % round(snap["seven_day"]["pct"]))
model = (data.get("model") or {}).get("display_name", "")
print(" | ".join([x for x in [model] + parts if x]))
