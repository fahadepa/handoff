---
name: token-guard
description: Use before spawning agents or starting a task likely over 20k tokens, and whenever the user writes in a non-English language, to save tokens and state the cost with a margin of error.
---
# Token guard
Language: restate a non-English request as one English line in your thinking; plan, brief agents, write notes and memory in English; reply short in the user's language. Input already cost tokens; the saving is in your own work and agent briefs.
Forecast, one line before big work: `Est ~X-Y k tokens (+-30%), N agents; plan 5h ~a% -> ~b%`.
Rules of thumb: small fix 10-25k; feature 50-120k; audit/report 100-250k. A fork costs context + work (needs the current context size); a cold agent about 30k to start. Fewer larger agents beat many tiny ones.
Actual percent comes from the status line (Claude Code's own `rate_limits`); the hook injects it. After the task compare estimate and actual, and correct your next estimate.
