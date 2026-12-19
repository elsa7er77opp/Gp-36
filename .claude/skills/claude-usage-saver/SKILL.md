---
name: claude-usage-saver
description: Always active for Ahmed - reduce unnecessary context, tool calls, retries, and verbose output while keeping correctness and required checks. Arabic triggers include وفر الليمت، قلل الاستهلاك، متحرقش الليمت.
---

# Usage saver

Ahmed's standing rule (20 Nov 2026): apply this in every task, together with AGENTS.md. Where AGENTS.md requires something (evidence, verification, approvals, Haiku delegation of routine work), that wins over saving usage.

## Choose the smallest sufficient workflow
- Answer simple questions directly when context suffices; no tools or agents just to show activity.
- For substantive work, state the deliverable and completion condition briefly; execute authorized work without repeatedly asking to continue.
- Ask only when missing information affects correctness, scope or authorization; otherwise assume reasonably.
- Stay within scope: no unsolicited audits, rewrites, variants, documentation or refactors.

## Keep context small
- Reuse earlier results; re-read only when changed, missing or needing verification.
- Search before opening files; read only needed sections. Avoid dumps of repos, generated assets, dependency folders, whole logs.
- Filter large logs/data with tools; never treat truncated output as complete.
- Load only needed skills; browse only when freshness or citations need it.

## Avoid wasteful execution
- Batch independent lookups. One main agent; routine steps to the routine-worker (Haiku) subagent; no duplicated investigation.
- Inspect failures before retrying; report persistent blockers instead of looping.
- Bounded waits for running jobs, no rapid polling.
- Focused edits; checks proportional to impact plus required checks; never skip meaningful verification.

## Deliver and stop
- Ahmed's language; lead with the result, essential evidence and limits; no repetition of plans or logs.
- Deliver the complete artifact; stop when done and verified.

Behavioral instructions only: never claim to change limits, budgets, caching or settings, or invent quota savings.
