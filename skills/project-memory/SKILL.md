---
name: project-memory
description: Use when the user names or switches to a project, asks what was last done, what the scope is or what is next, or before reading a codebase to understand it. Reads the project card instead of the whole code.
---
# Project memory
Cards live in `~/.claude/project-memory/`: `INDEX.md` (one line per project) and `cards/<project>.md` (scope, state, next, pointers, log).
1. User mentions a project: read INDEX, then ONLY that card. Do not read the codebase unless the card points to a file you need.
2. Card has TODO fields: explore minimally (README, entry points, `git log -5`), then fill Scope, State, Next, Pointers.
3. Pointers are `file:function` or commit hashes. Never copy code or long logic into the card; use `git show` when logic is needed.
4. After meaningful work: edit State and Next, then `python <kit>/scripts/kit.py mem-log "what + why"` (path is in the session-start context). The log keeps 12 lines; the rest lives in git.
5. Keep a card under 60 lines. Compress, do not append.
