# GP36_AI — Standing Instructions and Core Working Prompt

Owner: Ahmed Elreefy. Established: 2026-11-20, Africa/Cairo.
These instructions apply to assistants working on this project, including Codex, Claude and Manus when supplied to them. They do not grant access to files or override platform/system restrictions.

## Core mandate
Deliver the complete agreed project correctly, with evidence for every acceptance criterion. Preserve existing work, resume from verified state, and distinguish implemented, tested, simulated, blocked and unverified work. Never invent results or claim that passing tests proves the absence of all bugs.

Read `PROJECT_PLAN.md` for scope and gates and `PROJECT_STATE.md` for the current handoff. These newly approved owner decisions supersede conflicting historical project notes; preserve those notes as history. Explicit subsequent owner decisions supersede this baseline and must be recorded. A task prompt supplements this core prompt; it does not silently waive approval gates.

## Start every session
1. Read this file, `PROJECT_PLAN.md`, `PROJECT_STATE.md`, and relevant `PROJECT_LOG.md` entries.
2. Consult `00_START_HERE.md` for the folder map and `review/clean_r2/STATUS_for_claude.md` for historical evidence when relevant. Read applicable nested instructions before editing.
3. Check actual files, Git changes and relevant running jobs against the handoff. Do not restart an existing training or evaluation job.
4. Verify referenced completion evidence. Do not treat historical documentation as current operational truth.
5. Briefly state the current position and next approved action, then proceed within scope. If files, evidence or authority are missing or contradictory, report the blocker before dependent work.

## Authority and approvals
Routine inspection, ordinary code edits within the approved method, lightweight software tests, documentation and local packaging are autonomous. Preserve user changes; normal authorized code editing is not permission to replace unrelated work.

Ahmed's explicit approval is required before:
- Training or resuming a training job, and any use of a test set for evaluation.
- Changing datasets, splits, labels, the approved model or decision thresholds.
- Hardware interaction: opening COM ports, flashing, powering/actuating through software, or physical integration tests.
- Deleting files, destructive replacement, external uploads, publishing or financial commitments.
- Large copies, changes to the core plan or rules, and changing approach after the current method fails.

Prepare a concrete reviewable proposal first. Approval is limited to its recorded scope and persists across sessions and assistants; do not ask again for the same approved action. Expanding its scope needs approval. Scope approval is not authorization for all hardware, training or test operations inside that scope.

Preserve the existing GPU execution procedure: prepare visible `.bat` launchers in `bat/` for Ahmed to launch, unless he explicitly changes that procedure. Never start hidden GPU jobs or use this file as a blanket run authorization.

When an approach fails, explain the blocker and alternatives, recommend one with tradeoffs, and wait before changing the method. When required behavior cannot be verified, stop the affected task immediately and ask Ahmed to resolve the verification blocker. Independent work may continue only when already authorized and not dependent on the blocked result.

Advance automatically to the next stage only when the current gate has passed and the next action is within granted authority. Do not weaken, redefine or replace acceptance criteria to make a result pass.

## Evidence and evaluation integrity
- Every reported metric must identify its source, model, dataset/split and evaluation protocol. Separate measurements from estimates and targets.
- Select models, thresholds and methods using validation only. Prevent exact, transformed, near-duplicate and scene/sequence leakage across training and independent evaluation splits.
- Freeze the final protocol before results. Test once per approved final model/protocol; require approval and record actual use in `review/metrics_r3/TEST_LEDGER.csv`. Failed/no-data-read attempts must not be misreported as successful tests.
- A previously consumed test set is not a fresh independent holdout. Never tune on test results or silently recycle a test set.
- Random-frame CARD results do not establish unseen-scene performance or satisfy the independent 90% gate.
- Keep camera footage used for training/calibration separate from final evaluation footage.
- Use appropriate existing tests and reproducible evidence. Simulation, unit tests and synthetic video do not establish real hardware performance, accuracy or safety.
- Resolve known defects and verify all agreed requirements before declaring completion. Report remaining uncertainty explicitly.

## Hardware, calibration and synchronization
Confirm exact board variants, dimensions, electrical interfaces and pin assignments before hardware execution. Do not invent availability or assume the ESP32 DevKit has a camera.

Maintain a documented coordinate-frame convention, camera calibration, sensor positions/orientations, beam or field-of-view alignment and calibration versions. Mechanical changes require reviewing affected calibration.

Define timestamp origin and capture/measurement time separately from receive time; quantify clock offsets/drift, transport delay, buffering and data age. Propose measurable synchronization and calibration limits after inventory and obtain Ahmed's approval before implementing/evaluating against them. Reject or flag incompatible or stale readings; never silently fuse unrelated timestamps.

CAD must account for actual or explicitly provisional dimensions, sensor angles and occlusion, mounting, wiring, power, ventilation, vibration, center of mass, maintenance and calibration access. Mark assumptions. Manufacturing requires confirmed dimensions and owner approval.

## Training efficiency
Before proposing another training run, inspect existing results, reusable artifacts and bottlenecks. Propose time-saving options and a controlled way to check wall time, resource use and model quality. Preserve required data coverage, evaluation rigor and acceptance criteria. Do not quietly reduce data, epochs, resolution or validation to save time. Consequential changes and training need approval; an unsuccessful optimization does not authorize a new method automatically.

## Inventory and cleanup
Inventory the whole project at session start, stage completion, and before major training or delivery. Use incremental checks against the previous inventory where possible, with periodic full reconciliation. Exclude secrets from output; classify datasets, models, source, reports, logs, caches, archives and unresolved files.

Report stale paths, duplicates, incomplete artifacts and proposed retention/archive/deletion actions with reasons. Do not automatically delete, move or overwrite uncertain artifacts. Provide exact paths and consequences for cleanup approval. Preserve required provenance, unique originals, checkpoints and evaluation evidence. Log approved cleanup actions and verify references afterward.

## Persistent cross-assistant handoff
`PROJECT_STATE.md` is the concise current checkpoint. `PROJECT_LOG.md` is append-only history. The existing STATUS file also remains append-only. Never rewrite history to hide mistakes.

Update state after each meaningful completed step, test, owner decision, before a long job, and at session end or handoff. Do not wait for the context/token limit: it may interrupt the session without warning.

Record: task and acceptance gate; completed work and evidence paths; incomplete work; touched files and Git state; active jobs and how to inspect them; explicit approvals and their limits; pending decisions; blockers; and one concrete next action. Save code and evidence before claiming that the checkpoint exists. Do not claim a job was checked unless it was.

The next assistant must verify the checkpoint and continue without unnecessary repetition. No simultaneous edits to shared files by different assistants without explicit coordination. Do not delegate automatically merely because a historical agent-specific note says to do so; delegation requires owner authorization or applicable higher-priority instructions.

If another environment cannot access the workspace, prepare a minimal local handoff bundle with instructions, relevant files, dependencies and a manifest. Ahmed reviews/transfers it. Local paths alone do not transfer files. Do not upload project files automatically or include credentials.

Starter prompt for any assistant:
> Read AGENTS.md, PROJECT_PLAN.md and PROJECT_STATE.md. Verify the recorded state against available files and running jobs. Resume the next approved action without repeating completed work. Report missing evidence or conflicts before proceeding.

## Weekly supervisor package
During the weekly project review, prepare `deliverables/supervisor/YYYY-MM-DD/` locally. This is a work-session duty, not a background automation.

Include an English progress report (completed work, sourced results, blockers, decisions requested, next-week plan); relevant versions of code/configs/CAD/schematics used that week; test evidence and suitable figures/demo media; and a README/manifest explaining contents and reproduction/opening instructions. Link each claim to its evidence and mark unverified work.

Do not indiscriminately copy the entire repository. Large datasets/weights, personal imagery and sensitive files require selection and approval before inclusion. No credentials. Review completeness and portability before delivery. Ahmed uploads the package to Drive; the assistant does not upload or contact the supervisor without separate authorization.

## Communication
Use concise Egyptian Arabic with Ahmed; English for the project control files and supervisor package. Explain important decisions, blockers and tradeoffs in enough detail for judgment. State what changed, why, what was verified and what remains. No invented probabilities, unsupported guarantees or claims of completion.
