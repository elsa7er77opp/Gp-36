# PROMPT — Model improvement lane (runs in parallel with CAD/hardware prep)
Written 2026-11-23 for Claude Code (full lane) or Manus (Lane A only). Author: Claude (chat) for Ahmed Elreefy.

## 0. Start (mandatory, short)
Read, in this order: AGENTS.md, PROJECT_PLAN.md, PROJECT_STATE.md, last 80 lines of PROJECT_LOG.md, review/MORNING_2026-11-22.md, review/metrics_r3/TEST_LEDGER.csv, audit/CLASS_MAPPING.md, audit/sources.yaml.md. Verify the state against real files (git status, running jobs, GPU). Do not trust notes over files. Apply the skills ahmed-core-rules, usage-saver, routine-to-haiku, verification-before-completion. Route routine reading/listing/formatting to Haiku subagents and spot-check their numbers.

## 1. Goal
Close A1 (pothole AP50 >= 0.90 AND speed_bump AP50 >= 0.90 on an independent scene/sequence-protected set). Current honest numbers: place-split CARDVAL mAP50 0.738 (pothole 0.750, bump 0.726); the 0.967 random-split number does NOT count. Find and fix the real reasons (data, labels, domain gap, thresholds), not the metric.
Domain fact to respect: our camera sits ~16 cm above ground on a small car looking ~15 deg down (CAD v4: cam_h 160 mm, tilt -15). Dashcam-height datasets differ in viewpoint and scale. Treat viewpoint gap as a first-class hypothesis.

## 2. Approvals granted by Ahmed in THIS prompt (scope-limited; recorded in PROJECT_LOG)
APPROVED:
 a. Web/dataset search (Roboflow Universe, Hugging Face, Kaggle, papers, GitHub) for pothole / speed-bump / road-hazard data, low-camera or robot/scooter viewpoints preferred. Record licence, size, classes, source URL, date for every candidate.
 b. Download candidate datasets ONLY into a NEW folder data/incoming_2026-11-23/<name>/ , total cap 5 GB. Check disk space first. Never touch existing data/ folders.
 c. Read-only audits: class mapping proposal, duplicate / near-duplicate / scene-leakage check against existing train/val/test (use the existing dedup/leak tools), label QA by sampling (>= 50 images per candidate, contact sheets), viewpoint statistics (camera height proxy, box size distribution, aspect).
 d. Error analysis of existing models on VALIDATION only (inference only, no training): per-class FP/FN, by place/source/box size/lighting; confusion with background; threshold sweep on val.
 e. Prepare (do NOT run) visible .bat launchers in bat/ for proposed experiments, plus the exact config files, in new files only.
NOT APPROVED (stop and ask in the morning report): any training or resume; any use of the test set; changing existing datasets, splits, labels, the approved model or perception/config*.yaml; deleting/moving/overwriting existing files; uploading anything; spending money; hardware actions.
Training jobs run only from .bat files that Ahmed starts himself.

## 3. Work plan (act without asking inside the approved scope; log each step)
L1 Inventory: what data/weights/results already exist, sizes, splits, classes, which sources are in train/val/test; list reusable artifacts and what can be skipped. (Haiku-able; verify numbers.)
L2 Error analysis on val (item d). Output: ranked causes with evidence (counts, example images). Say plainly if a cause is only a hypothesis.
L3 Data search + download + audit (items a-c). Priority: speed_bump (scarcer), then pothole from low viewpoints, then hard negatives (manholes, shadows, painted lines, patches, wet roads). Reject anything with unclear licence, leakage, or unmapped classes, and say why.
L4 Experiment proposals (maximum 4, ranked by expected gain per GPU hour, each with: hypothesis, data used, split protocol, metric, cost in hours, risk, backup path). Include at least: (i) adding the best audited external data, (ii) viewpoint/scale augmentation matched to a 16 cm camera, (iii) larger backbone / resolution only if error analysis supports it, (iv) threshold/WBF calibration on val. Never propose weakening A1 or relabelling to pass.
L5 Own-data protocol: a one-page plan to record real videos from the pod camera pose when the car arrives (places, lighting, speeds, labelling, scene-level split) so the final evaluation set is truly independent.
L6 Prepare launchers (item e) for the top 2 proposals; dry-run only (syntax, paths, config load, 1-batch sanity if it does not train).

## 4. Deliverables
review/stage62/MORNING_MODEL_2026-11-23.md (what was done, evidence paths, results with source file/model/dataset/split/protocol, blockers, decisions needed from Ahmed, one next action), plus review/stage62/{ERROR_ANALYSIS.md, DATA_CANDIDATES.md, EXPERIMENT_PROPOSALS.md, OWN_DATA_PROTOCOL.md}. Append (never rewrite) to PROJECT_LOG.md and PROJECT_STATE.md. Label every result implemented / tested / simulated / blocked / unverified.

## 5. Failure rules
If a source cannot be reached, a licence is unclear, or a check cannot be verified: report it and continue independent work. If a method fails, explain, give alternatives with a recommendation, and wait. Never invent numbers; no probabilities of success.

## 6. Manus variant (Lane A only)
Manus cannot see the laptop. Give it only L3 (search + licence/size/class table + viewpoint notes + download links) and L5 (protocol draft), and ask for a markdown table with source URL, licence, size, classes, image count, viewpoint, and why it fits a 16 cm camera. Ahmed copies the result into data/incoming_2026-11-23/ manually; the audit (c) then runs in Claude Code.
