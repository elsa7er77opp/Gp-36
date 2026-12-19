# GP36_AI - notes for Claude Code

Start with `00_START_HERE.md` (folder map) and `review/clean_r2/STATUS_for_claude.md` (append-only log). Talk to Ahmed in short Egyptian Arabic.

## Standing rules
- No invented numbers; every number with its source file.
- Test sets used once, only with Ahmed's explicit OK, recorded in `review/metrics_r3/TEST_LEDGER.csv`. Selection on val only. Accept rule written in STATUS before a run.
- No deletion or overwrite unless Ahmed asks. No images/weights leave the laptop unless he asks. Ask before big copies.
- GPU jobs only from visible `.bat` files in `bat/` that Ahmed double-clicks. No COM port, flashing or hardware without his OK.
- Plans give a ready backup path for every blocker, never success probabilities.

## Delegation rule (cost saving)
- Any routine, well-defined task (reading/summarising files or logs, listing folders, running existing tests or scripts and reporting output, copying numbers from result files, formatting, converting, writing .bat from a template, code search) goes to the `routine-worker` subagent (Haiku). Do not do it in the main model.
- The main model keeps: decisions (model choice, accept rules, thresholds), anything touching test sets or TEST_LEDGER, STATUS entries, GPU runs, hardware/COM ports/flashing, git, deletes/overwrites, and final numbers that go to the supervisor.
- Any number from routine-worker that goes into a report or to the supervisor is spot-checked against its source file before use.

## Owner-approved cross-assistant baseline — 2026-11-20
Read `AGENTS.md`, `PROJECT_PLAN.md`, and `PROJECT_STATE.md` before starting work; consult `PROJECT_LOG.md` for subsequent decisions. Ahmed approved this new shared baseline for Claude, Codex and other assistants. It supersedes conflicting historical instructions above, including automatic routine-worker delegation. Preserve the old notes as history. Resume only after verifying files and running jobs against the checkpoint. All action-specific owner approvals in the new baseline remain required; no blanket hardware/training/test authorization is granted by this bridge.

## Owner exception — 2026-11-20 16:56
Ahmed confirmed the baseline above applies exactly as written, with one exception: routine, well-defined work IS delegated to the `routine-worker` subagent (Haiku), as in the "Delegation rule" section. All approval gates in AGENTS.md still apply. Recorded in PROJECT_LOG.md.

## Owner decision — 2026-11-20 18:20
The skill in `.claude/skills/claude-usage-saver/` is always active, like the other strict rules. It never weakens evidence, verification or approvals (AGENTS.md wins where they conflict). Recorded in PROJECT_LOG.md.
