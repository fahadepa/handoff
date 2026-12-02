# fahad-project-memory

Zero-config plugin for Claude Code. Install once; it works in every project.

## What it does
- **Project memory:** one small card per project (scope, state, next, pointers, short log) plus a one-line-per-project index, stored in `~/.claude/project-memory/`. Ask about any project, in any session, and Claude reads the card, not the codebase. Logic stays in git; cards only point to files and commits.
- **Automatic handoff:** when you switch Claude accounts, the new session gets the index and the project card and a "don't worry, everything is handed over, just continue" message. When your 5-hour limit passes 85%, Claude is told to update the card first.
- **Usage band:** above the prompt, the exact plan limits Claude Code reports: `◔ Session ▰▰▰▱▱▱▱▱▱▱▱▱ 24% resets in 3h 12m (4:30 PM) │ ▦ Week ▰▰▰▰▰▰▰▱▱▱▱▱ 61% resets Mon 8 Dec`. Clock glyph fills with use; green, amber (60%), red (85%). Redrawn every minute. It starts as one short line (`◔ 37% 3h10m  ▦ 62%  ▤ 32%`); `[+]` expands it, `[–]` shrinks it back, `[x]` hides it to a small `usage` button. The choice is remembered across sessions. (The engine places this row itself, so it cannot be dragged elsewhere.)
- **Context + compaction:** the band also shows how full the context window is (`▤ Context ▰▰▰▰▰▰▰▰▱▱▱▱ 77%`). Before any compaction (manual or auto) a PreCompact hook saves a **full record**: the whole transcript (gzip, nothing removed) plus a readable digest (every user request verbatim, files written, commands run, assistant statements) in `~/.claude/project-memory/records/<project>/`. The new context starts with a pointer to it, so no detail is lost, and the user sees a message ("Context was compacted, but don't worry: <you> has taken care of it") in the UI, as a toast and in Claude's first reply. Where the band is not drawn (for example some editor extensions) a short status line shows the same numbers. Last 5 records per project are kept.
- **Measured tokens:** summed from your local transcripts (last 5 h and 7 d).
- **No co-author trailer:** the engine's commit trailer and PR footer are blanked (`attribution.text` hook), and the rule is added to every session's context. Commits made with this plugin carry no Claude co-author line.
- **Token habits:** work and agent briefs in English, short replies in your language, a cost estimate with margin of error before agents.

## Install
```
/plugin marketplace add fahadepa/handoff
/plugin install fahad-project-memory@fahad-plugins
```
Needs Python 3.8+ (stdlib only).

## Honest limits
- Translating your message does not refund the tokens it already cost. The saving is in Claude's own work and in agent briefs. Writing prompts in English saves most.
- Plan percentages appear only for claude.ai Pro/Max after the first response (Claude Code limitation). Weighted token counts are a proxy (API price ratios), not the plan's real formula.
- Account-switch detection reads an undocumented key in `~/.claude.json` (hashed, never stored in clear). If Claude Code changes it, detection silently stops; nothing breaks.
- The hooks are Python scripts (3.8+, stdlib only), so a directory review may look at them. Nothing is installed or downloaded at run time.
- Memory is per machine. To move machines, copy `~/.claude/project-memory/`.
- Card quality depends on Claude updating it; hooks only record git facts.

## Privacy
Everything is local. No network calls. See [PRIVACY.md](PRIVACY.md) for exactly what is read and written. Cards hold no code and should hold no secrets; `CLAUDE.local.md` and handoff files are added to the project's `.gitignore`.

MIT licensed.
