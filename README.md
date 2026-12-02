# fahad-project-memory

Zero-config plugin for Claude Code. Install once; it works in every project.

## What it does
- **Project memory:** one small card per project (scope, state, next, pointers, short log) plus a one-line-per-project index, stored in `~/.claude/project-memory/`. Ask about any project, in any session, and Claude reads the card, not the codebase. Logic stays in git; cards only point to files and commits.
- **Automatic handoff:** when you switch Claude accounts, the new session gets the index and the project card and a "don't worry, everything is handed over, just continue" message. When your 5-hour limit passes 85%, Claude is told to update the card first.
- **Measured usage:** tokens summed from your local transcripts (5 h and 7 d), plus the exact plan-limit percentages from Claude Code's own status line data (`rate_limits`), shown in the status line.
- **Usage always visible:** a status entry appears as soon as Claude opens and updates whenever a window moves a point: `Session 24% (resets 3h12m) | Week 41% (resets 4d)`.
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
- Plugins cannot ship a status line, so on first session the kit adds one to `~/.claude/settings.json` only if you have none (or replaces its own). Delete the `statusLine` entry to opt out.
- Memory is per machine. To move machines, copy `~/.claude/project-memory/`.
- Card quality depends on Claude updating it; hooks only record git facts.

## Privacy
Everything is local. No network calls. Cards hold no code and should hold no secrets; `CLAUDE.local.md` and handoff files are added to the project's `.gitignore`.

MIT licensed.
