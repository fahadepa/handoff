# Privacy

fahad-project-memory runs entirely on your machine. It makes no network requests and sends nothing to the author or to any third party.

What it reads
- Claude Code transcripts under `~/.claude/projects/**/*.jsonl`, read-only, only to add up token counts (no message text is stored or copied).
- `~/.claude.json`: one account identifier, hashed (first 12 hex characters of SHA-256) and kept only to notice an account switch. Your email is never read or stored.
- `git config user.name` and the current project's git log and status, for the project card.

What it writes (all local)
- `~/.claude/project-memory/` : `INDEX.md`, `cards/<project>.md`, `.state.json`.
- `~/.claude/project-memory/records/<project>/<time>/`: before a compaction, a gzip copy of that session's transcript and a digest (local only, last 5 kept). Delete the folder any time.
- In a git project: `CLAUDE.local.md` (a pointer to the card) and two lines in `.gitignore`.

What it changes in a session
- Adds a short instruction block to the session context (project memory rules, no co-author trailer).
- Blanks Claude Code's commit and pull-request attribution text.
- Shows a usage band above the prompt from the plan limits Claude Code itself reports.

It does not change `settings.json`, permissions or credentials, and collects no personal data. Delete `~/.claude/project-memory/` to remove everything it stored.
