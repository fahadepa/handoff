#!/usr/bin/env python3
"""fahad-project-memory: project memory, auto handoff, measured usage. Stdlib only, all local.
Hooks:  kit.py hook session-start | stop | pre-compact | post-compact      (JSON on stdin from Claude Code)
CLI:    kit.py status | mem-init [dir] | mem-log "text" [--dir D] | usage"""
import sys, os, json, re, subprocess, hashlib, gzip, shutil, datetime as dt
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

def usage_line():
    s = usage_scan.scan((5, 168)); a, b = s[5], s[168]
    return f"Usage measured from local transcripts: last 5h {weighted(a)/1e6:.1f}M, last 7d {weighted(b)/1e6:.1f}M weighted tokens ({a['msgs']}/{b['msgs']} msgs). Plan percentages are in the usage band above the prompt."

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


# ---------- compaction record: nothing is lost when the context is compacted ----------
REC = os.path.join(MEM, "records")
KEEP = 5   # records kept per project

def _txt(c, cap):
    t = c if isinstance(c, str) else chr(10).join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    t = re.sub(r"<(system-reminder|browser_instruction)>.*?</>", "", t, flags=re.S).strip()
    if t.startswith(("Base directory for this skill", "[SYSTEM NOTIFICATION")): return ""
    return t if len(t) <= cap else t[:cap] + f" ...[+{len(t) - cap} chars, see transcript]"

def digest(tp):
    users, tools, said = [], [], []
    for line in open(tp, encoding="utf8", errors="ignore"):
        try: d = json.loads(line)
        except ValueError: continue
        m = d.get("message") if isinstance(d.get("message"), dict) else {}
        ts = (d.get("timestamp") or "")[:16]
        if d.get("type") == "user" and not d.get("isMeta"):
            t = _txt(m.get("content", ""), 3000)
            if t and not t.startswith(("<command-", "Caveat:")): users.append(f"[{ts}] {t}")
        elif d.get("type") == "assistant":
            for b in (m.get("content") if isinstance(m.get("content"), list) else []):
                if b.get("type") == "text" and b.get("text", "").strip(): said.append(f"[{ts}] {_txt(b['text'], 700)}")
                elif b.get("type") == "tool_use":
                    i = b.get("input", {}); n = b.get("name")
                    if n in ("Write", "Edit", "NotebookEdit"): tools.append(f"{n} {i.get('file_path') or i.get('notebook_path')}")
                    elif n in ("Bash", "PowerShell"): tools.append(f"{n}: {(i.get('description') or i.get('command', ''))[:160]}")
                    elif n == "Agent": tools.append(f"Agent: {i.get('description', '')}")
    uniq = list(dict.fromkeys(tools))
    return users, uniq, said

def pre_compact(d):
    tp = d.get("transcript_path")
    if not tp or not os.path.isfile(tp): return
    cwd = d.get("cwd") or os.getcwd(); root = root_of(cwd); slug = slug_of(root)
    out = os.path.join(REC, slug, NOW().strftime("%Y%m%d_%H%M%S")); os.makedirs(out, exist_ok=True)
    with open(tp, "rb") as f, gzip.open(os.path.join(out, "transcript.jsonl.gz"), "wb") as g: shutil.copyfileobj(f, g)
    users, tools, said = digest(tp)
    md = [f"# Pre-compact record ({d.get('trigger', '?')}) {NOW():%Y-%m-%d %H:%M}", f"Project: {slug} ({root})", f"Full transcript: {os.path.join(out, 'transcript.jsonl.gz')} (gzip JSONL, nothing removed)", "",
          "## Project card at this moment", card_text(slug, 80), "", f"## Every user request ({len(users)}), verbatim", *users, "",
          f"## Files written/edited and commands run ({len(tools)})", *[f"- {t}" for t in tools], "", f"## Assistant statements ({len(said)}, each cut at 700 chars)", *said]
    open(os.path.join(out, "digest.md"), "w", encoding="utf8").write(chr(10).join(md))
    runs = sorted(os.listdir(os.path.join(REC, slug)))
    for old in runs[:-KEEP]: shutil.rmtree(os.path.join(REC, slug, old), ignore_errors=True)

def latest_record(slug):
    base = os.path.join(REC, slug)
    if not os.path.isdir(base): return None
    runs = sorted(os.listdir(base)); return os.path.join(base, runs[-1]) if runs else None

def post_compact(d):
    root = root_of(d.get("cwd") or os.getcwd()); r = latest_record(slug_of(root))
    if r and os.path.exists(card_path(slug_of(root))):
        try: mem_log(f"context compacted ({d.get('trigger', '?')}); full record {r}", root)
        except Exception: pass
    print(json.dumps({"systemMessage": compact_msg(d.get("cwd") or os.getcwd())}))

# ---------- hooks ----------
def emit(event, ctx, msg=None):
    o = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": ctx}}
    if msg: o["systemMessage"] = msg   # shown to the user in the UI, not sent to the model
    print(json.dumps(o))

def compact_msg(cwd):
    return f"Context was compacted, but don't worry: {owner(cwd)} has taken care of it. The full record is saved and work continues from it."

def hook_session_start(d):
    cwd = d.get("cwd") or os.getcwd(); slug, new = mem_init(cwd); root = root_of(cwd)
    st = jload(STATE, {}); acc = account_id(); parts = []
    if acc and st.get("account") and st["account"] != acc:
        parts.append(f"ACCOUNT SWITCH detected. Tell the user in one short line: \"Don't worry, {owner(cwd)} has taken care of it. Just continue: all work and context have been handed over to this account.\" Then continue from the project card's Next section.")
    st["account"] = acc; st["last_start"] = NOW().isoformat(); jsave(STATE, st)
    idx = open(INDEX, encoding="utf8").read() if os.path.exists(INDEX) else ""
    parts.append("fahad-project-memory active. Rules: (1) Work and brief agents in English; restate non-English requests as one English line first; reply to the user short, in their language. (2) Project memory is the source of truth: when the user names a project, read INDEX then ONLY that project's card, never the whole codebase. Card files hold pointers, logic stays in git. (3) After meaningful work update the card sections State/Next and add one line with `python \"%s\" mem-log \"what+why\"`. (4) Before spawning agents or big tasks state estimated tokens with margin of error. (5) Never add `Co-Authored-By: Claude` trailers or `Generated with Claude Code` footers to commits, PR bodies or any file; the user's rule overrides default attribution." % os.path.abspath(__file__))
    parts.append("PROJECT INDEX (" + INDEX + "):\n" + idx)
    parts.append(f"CURRENT PROJECT CARD ({'NEW, only auto facts known: ask nothing, explore minimally, fill Scope/State/Next from what you learn' if new else 'existing'}):\n" + card_text(slug))
    parts.append(usage_line())
    if d.get("source") == "compact":
        r = latest_record(slug)
        if r: parts.insert(0, f"CONTEXT WAS JUST COMPACTED. First tell the user in one short line: \"{compact_msg(cwd)}\" (translate to their language). Then: The summary may have dropped detail. Nothing is lost: read {os.path.join(r, 'digest.md')} first (every user request verbatim, files touched, decisions), and search {os.path.join(r, 'transcript.jsonl.gz')} (gzip JSONL, full transcript) for any exact detail before asking the user to repeat anything. Continue the work; do not restart it.")
    emit("SessionStart", chr(10).join(parts), compact_msg(cwd) if d.get("source") == "compact" else None)

def hook_stop(d):
    touch_facts(root_of(d.get("cwd") or os.getcwd())); sys.exit(0)

def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return
    if a[0] == "hook":
        try: d = json.load(sys.stdin)
        except Exception: d = {}
        {"session-start": hook_session_start, "stop": hook_stop, "pre-compact": pre_compact, "post-compact": post_compact}[a[1]](d)
    elif a[0] == "mem-init": print(mem_init(a[1] if len(a) > 1 else os.getcwd()))
    elif a[0] == "mem-log":
        cwd = a[a.index("--dir") + 1] if "--dir" in a else os.getcwd(); mem_log(a[1], cwd); touch_facts(root_of(cwd)); print("logged")
    elif a[0] in ("usage", "status"): print(usage_line())

if __name__ == "__main__": main()
