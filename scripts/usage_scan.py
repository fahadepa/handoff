"""Measured token usage from local Claude Code transcripts (stdlib, read-only, nothing leaves the machine)."""
import glob, json, os, datetime as dt

def _root():
    return os.path.join(os.path.expanduser("~"), ".claude", "projects")

def scan(hours_list=(5, 168), now=None):
    """Return {hours: {'in','out','cache_w','cache_r','msgs'}} summed over all projects. Dedupes repeated message ids."""
    now = now or dt.datetime.now(dt.timezone.utc)
    cut = {h: now - dt.timedelta(hours=h) for h in hours_list}
    res = {h: dict(inp=0, out=0, cache_w=0, cache_r=0, msgs=0) for h in hours_list}
    oldest = min(cut.values()).timestamp()
    seen = set()
    for f in glob.glob(os.path.join(_root(), "**", "*.jsonl"), recursive=True):
        try:
            if os.path.getmtime(f) < oldest: continue
            with open(f, encoding="utf8", errors="ignore") as fh:
                for line in fh:
                    if '"usage"' not in line: continue
                    try: d = json.loads(line)
                    except ValueError: continue
                    m = d.get("message")
                    u = m.get("usage") if isinstance(m, dict) else None
                    ts = d.get("timestamp")
                    if not u or not ts: continue
                    key = (m.get("id"), d.get("requestId"))
                    if key != (None, None):
                        if key in seen: continue
                        seen.add(key)
                    t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    for h, c in cut.items():
                        if t >= c:
                            r = res[h]; r["msgs"] += 1
                            r["inp"] += u.get("input_tokens", 0); r["out"] += u.get("output_tokens", 0)
                            r["cache_w"] += u.get("cache_creation_input_tokens", 0); r["cache_r"] += u.get("cache_read_input_tokens", 0)
        except OSError:
            continue
    return res

if __name__ == "__main__":
    for h, r in scan().items(): print(h, "h:", r)
