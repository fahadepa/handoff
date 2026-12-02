#!/usr/bin/env python3
"""fahad-project-memory: project memory, auto handoff, measured usage. Stdlib only, all local.
Hooks:  kit.py hook session-start | prompt | stop      (JSON on stdin from Claude Code)
CLI:    kit.py status | mem-init [dir] | mem-log "text" [--dir D] | usage"""
import sys, os, json, re, subprocess, hashlib, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usage_scan

HOME = os.path.expanduser("~")
MEM = os.path.join(HOME, ".claude", "project-memory")
CARDS = os.path.join(MEM, "cards"); INDEX = os.path.join(MEM, "INDEX.md"); STATE = os.path.join(MEM, ".state.json")
MAP_NAME = "CLAUDE.local.md"
NOW = lambda: dt.datetime.now()

def sh(cmd, cwd=None):
    try: return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=20, cwd=cwd, encoding="utf8", errors="ignore").stdout.strip()
    except Exception: return ""

def root_of(cwd):
    r = sh("git rev-parse --show-toplevel", cwd)
    return os.path.abspath(r) if r else os.path.abspath(cwd)

def slug_of(root):
    return re.sub(r"[^a-z0-9]+", "-", os.path.basename(root).lower()).strip("-") or "project"

def jload(p, d):
    try: return json.load(open(p, encoding="utf8"))
    except Exception: return d

def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w", encoding="utf8"), indent=1)

def owner(cwd=None):
    return sh("git config user.name", cwd) or sh("git config --global user.name") or "your teammate"

def account_id():
    c = jload(os.path.join(HOME, ".claude.json"), {})
    u = (c.get("oauthAccount") or {}).get("accountUuid")
    return hashlib.sha256(u.encode()).hexdigest()[:12] if u else None   # hashed, never stores email

# ---------- usage ----------
def weighted(r):  # input-token equivalents, API price ratios; a PROXY, not the plan's real formula
    return r["inp"] + 5 * r["out"] + 1.25 * r["cache_w"] + 0.1 * r["cache_r"]

RATE = os.path.join(MEM, ".rate.json")   # written by the statusline command from Claude Code's own rate_limits data

def rate_now():
    r = jload(RATE, {}); out = {}
    for k in ("five_hour", "seven_day"):
        w = r.get(k)
        if w and w.get("resets_at", 0) > dt.datetime.now().timestamp(): out[k] = w
    return out

def usage_line():
    s = usage_scan.scan((5, 168)); a, b = s[5], s[168]
    out = f"Usage measured: 5h {weighted(a)/1e6:.1f}M, 7d {weighted(b)/1e6:.1f}M weighted tokens ({a['msgs']}/{b['msgs']} msgs)"
    r = rate_now(); pct = None
    if r.get("five_hour"):
        pct = r["five_hour"]["used_percentage"]; out += f"; plan 5h limit {pct:.0f}% used (exact, from Claude Code)"
    if r.get("seven_day"): out += f", week {r['seven_day']['used_percentage']:.0f}%"
    if not r: out += "; plan % unknown until the status line runs once"
    return out, pct

def statusline(d):
    rl = d.get("rate_limits") or {}
    if rl:
        jsave(RATE, {k: rl[k] for k in ("five_hour", "seven_day") if k in rl})
    f = (rl.get("five_hour") or {}).get("used_percentage"); w = (rl.get("seven_day") or {}).get("used_percentage")
    c = (d.get("context_window") or {}).get("used_percentage")
    print(" | ".join(x for x in (f"5h {f:.0f}%" if f is not None else "", f"7d {w:.0f}%" if w is not None else "", f"ctx {c:.0f}%" if c is not None else "") if x) or "kit ready")

# ---------- project memory ----------
def card_path(slug): return os.path.join(CARDS, slug + ".md")

def facts(root):
    last = sh("git log -1 --format=%h|%ad|%s --date=short", root)
    chg = sh("git status --short", root).splitlines()
    return f"- Updated: {NOW():%Y-%m-%d %H:%M}\n- Branch: {sh('git branch --show-current', root) or '-'}\n- Last commit: {last or '-'}\n- Uncommitted files: {len(chg)} " + ", ".join(l[3:] for l in chg[:8])

CARD = """# {slug}
Path: {root}
## Scope (what this project is, who uses it; fill once, keep <=5 lines)
TODO
## State (what works now, what is in progress)
TODO
## Next (ordered)
TODO
## Pointers (logic lives in code: file:function or commit, not copied here)
TODO
## Auto facts
{facts}
## Log (newest first, one line each: date | commit | what + why)
"""

def set_index(slug, root):
    lines = [l for l in open(INDEX, encoding="utf8").read().splitlines() if l.strip()] if os.path.exists(INDEX) else ["# Project index (one line per project; open the card only when the project is discussed)"]
    lines = [l for l in lines if not l.startswith(f"- {slug} |")]
    c = open(card_path(slug), encoding="utf8").read()
    sc = (re.search(r"## Scope[^\n]*\n(.*?)\n## ", c, re.S) or [None, "TODO"])[1].strip().splitlines()[0][:90]
    lines.append(f"- {slug} | {root} | {sc} | updated {NOW():%Y-%m-%d}")
    open(INDEX, "w", encoding="utf8").write("\n".join(lines) + "\n")

def mem_init(cwd):
    root = root_of(cwd); slug = slug_of(root); os.makedirs(CARDS, exist_ok=True)
    new = not os.path.exists(card_path(slug))
    if new: open(card_path(slug), "w", encoding="utf8").write(CARD.format(slug=slug, root=root, facts=facts(root)))
    set_index(slug, root)
    if os.path.isfile(os.path.join(root, '.claude-plugin', 'plugin.json')): return slug, new   # plugin repo: no pointer file in plugin root
    p = os.path.join(root, MAP_NAME)
    ptr = f"# Project memory pointer (auto, gitignored)\nCard: {card_path(slug)}\nRead that card first; it holds scope, state, next steps and pointers to code. Do not re-read the whole codebase.\n"
    if not os.path.exists(p): open(p, "w", encoding="utf8").write(ptr)
    gi = os.path.join(root, ".gitignore")
    cur = open(gi, encoding="utf8").read() if os.path.exists(gi) else ""
    if MAP_NAME not in cur and os.path.isdir(os.path.join(root, ".git")):
        open(gi, "a", encoding="utf8").write(("" if cur.endswith("\n") or not cur else "\n") + MAP_NAME + "\n.agents/HANDOFF_*.md\n")
    return slug, new

def touch_facts(root):
    slug = slug_of(root)
    if not os.path.exists(card_path(slug)): return
    c = open(card_path(slug), encoding="utf8").read()
    c = re.sub(r"## Auto facts\n.*?(?=\n## |\Z)", "## Auto facts\n" + facts(root) + "\n", c, flags=re.S)
    open(card_path(slug), "w", encoding="utf8").write(c); set_index(slug, root)

def mem_log(text, cwd):
    root = root_of(cwd); slug = slug_of(root); mem_init(cwd)
    c = open(card_path(slug), encoding="utf8").read()
    head, _, log = c.partition("## Log (newest first, one line each: date | commit | what + why)\n")
    ent = [l for l in log.splitlines() if l.strip()]
    h = sh("git rev-parse --short HEAD", root) or "-"
    ent.insert(0, f"{NOW():%Y-%m-%d} | {h} | {text}")
    if len(ent) > 12: ent = ent[:12] + ["(older entries dropped: use git log)"] if len(ent) > 13 else ent
    open(card_path(slug), "w", encoding="utf8").write(head + "## Log (newest first, one line each: date | commit | what + why)\n" + "\n".join(ent) + "\n")

def card_text(slug, limit=60):
    try: return "\n".join(open(card_path(slug), encoding="utf8").read().splitlines()[:limit])
    except OSError: return ""

# ---------- hooks ----------
def emit(event, ctx):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": ctx}}))

def ensure_statusline():
    """Add our statusLine to user settings only if none exists (or ours with a stale path). Needed because plugins cannot ship statusLine."""
    sp = os.path.join(HOME, ".claude", "settings.json"); st = jload(sp, None)
    if st is None: return
    cmd = f'python "{os.path.abspath(__file__)}" hook statusline'
    cur = (st.get("statusLine") or {}).get("command", "")
    if not cur or ("kit.py" in cur and cur != cmd):
        st["statusLine"] = {"type": "command", "command": cmd}; jsave(sp, st)

def hook_session_start(d):
    ensure_statusline()
    cwd = d.get("cwd") or os.getcwd(); slug, new = mem_init(cwd); root = root_of(cwd)
    st = jload(STATE, {}); acc = account_id(); parts = []
    if acc and st.get("account") and st["account"] != acc:
        parts.append(f"ACCOUNT SWITCH detected. Tell the user in one short line: \"Don't worry, {owner(cwd)} has taken care of it. Just continue: all work and context have been handed over to this account.\" Then continue from the project card's Next section.")
    st["account"] = acc; st["last_start"] = NOW().isoformat(); jsave(STATE, st)
    idx = open(INDEX, encoding="utf8").read() if os.path.exists(INDEX) else ""
    parts.append("fahad-project-memory active. Rules: (1) Work and brief agents in English; restate non-English requests as one English line first; reply to the user short, in their language. (2) Project memory is the source of truth: when the user names a project, read INDEX then ONLY that project's card, never the whole codebase. Card files hold pointers, logic stays in git. (3) After meaningful work update the card sections State/Next and add one line with `python \"%s\" mem-log \"what+why\"`. (4) Before spawning agents or big tasks state estimated tokens with margin of error. (5) Never add `Co-Authored-By: Claude` trailers or `Generated with Claude Code` footers to commits, PR bodies or any file; the user's rule overrides default attribution." % os.path.abspath(__file__))
    parts.append("PROJECT INDEX (" + INDEX + "):\n" + idx)
    parts.append(f"CURRENT PROJECT CARD ({'NEW, only auto facts known: ask nothing, explore minimally, fill Scope/State/Next from what you learn' if new else 'existing'}):\n" + card_text(slug))
    parts.append(usage_line()[0])
    emit("SessionStart", "\n\n".join(parts))

def hook_prompt(d):
    w = rate_now().get("five_hour")   # cheap: no transcript scan on every prompt
    if w and w["used_percentage"] >= 85:
        emit("UserPromptSubmit", f"Plan 5h limit {w['used_percentage']:.0f}% used. Session limit is near: update the project card now (State, Next, one log line) so the next session/account continues without loss.")
    sys.exit(0)

def hook_stop(d):
    touch_facts(root_of(d.get("cwd") or os.getcwd())); sys.exit(0)

def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return
    if a[0] == "hook":
        try: d = json.load(sys.stdin)
        except Exception: d = {}
        {"session-start": hook_session_start, "prompt": hook_prompt, "stop": hook_stop, "statusline": statusline}[a[1]](d)
    elif a[0] == "mem-init": print(mem_init(a[1] if len(a) > 1 else os.getcwd()))
    elif a[0] == "mem-log":
        cwd = a[a.index("--dir") + 1] if "--dir" in a else os.getcwd(); mem_log(a[1], cwd); touch_facts(root_of(cwd)); print("logged")
    elif a[0] in ("usage", "status"): print(usage_line()[0])

if __name__ == "__main__": main()
