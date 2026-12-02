---
name: session-handoff
description: Use when the session context says ACCOUNT SWITCH, when the plan limit is near (the hook says so), when the user says handoff or limit reached, or when starting from a card with a non-empty Next section.
---
# Session handoff
Handoff is automatic: the project card is the handoff. A new account or session starts with INDEX and the card injected.
- ACCOUNT SWITCH in context: say the one line given there to the user, then continue from the card's Next. Do not ask the user to re-explain.
- Limit near (>=85%): update the card now: State (what works), Next (ordered steps), Pointers (files and commits), one log line. List running agents and the files each owns in State.
- Never stop running agents yourself. Never put secrets, emails or personal data in a card.
