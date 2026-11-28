# GP36_AI — Approved General Plan

Owner: Ahmed Elreefy. Baseline approved through discussion on 2026-11-20 (Africa/Cairo).
Standing authority and workflow: `AGENTS.md`. Current execution checkpoint: `PROJECT_STATE.md`.

## Objective and scope
Design, implement and validate the complete multi-modal perception pod for the lab micro-mobility vehicle: hazard/object detection, camera and sensors, synchronization and calibration, tracking, fusion, vehicle decisions and stop behavior, mechanical/electrical integration, practical validation and academic documentation.

Required classes: pothole and speed_bump; COCO person, bicycle, car, motorcycle, bus, truck and dog. Detecting additional COCO classes does not automatically make them decision inputs.

Required disciplines: dataset engineering; model development/evaluation; perception integration; CAD and a suitable static FEA; electrical schematic, I/O and power budget; firmware and communication; IMU surface classification; tracking; fusion and state machine; stopping-distance/latency modelling; integration tests; reproducible reports, demo and academic deliverables.

Proposed optional improvements: 10 FPS, p95 <=150 ms, and displaying all COCO classes. Full autonomous navigation/path planning, segmentation, a new compute platform and merging the two detectors into one trained network are outside this baseline unless Ahmed approves a change.

## Mandatory acceptance criteria
| ID | Requirement | Evidence needed |
|---|---|---|
| A1 | Pothole AP50 >=0.90 AND speed_bump AP50 >=0.90 | Independent scene/sequence-protected evaluation, frozen protocol and approved test use; per-class results and provenance |
| A2 | End-to-end frame-to-decision latency p95 <=300 ms | Capture/measurement-aware timing logs of the complete path; measurement protocol frozen before evaluation |
| A3 | Processing rate >=5 FPS during operation | Sustained measured operational throughput; not inverse inference time alone |
| A4 | Absolute distance error <=6 cm within the approved measurement range | Reference-distance measurements, calibration and documented conditions |
| A5 | STOP within <=1 second when required streams/sensor data or communication are lost | Fault-injection evidence including actual vehicle stop behavior, with timing definition agreed before testing |
| A6 | IMU surface classification accuracy >=85% | Labelled independent recordings, split protocol and confusion matrix; intended classes bump/pothole/smooth |
| A7 | Tracking is implemented and validated | Owner-approved quality limits and test cases, still pending definition |
| A8 | Calibration and time synchronization are implemented and validated | Owner-approved error/time limits after hardware inventory, still pending definition |
| A9 | All agreed mechanical, electrical, firmware, integration and documentation requirements complete | Traceable requirement-to-test matrix and deliverables; no unresolved known defects in the agreed scope |

Report precision, recall and other agreed metrics alongside AP50; define any metric called 'accuracy' explicitly. Never substitute an average across classes for A1. Software-only or simulated results do not satisfy hardware criteria.

No criterion may be relaxed automatically. The distance range, synchronization tolerance, tracking metrics, fault timing details and other measurement protocols require explicit definition before claiming a pass. Earlier outline values such as 0.2–3 m range, dimensions, weight, battery duration, budget and dates are historical proposals, not newly confirmed limits.

## Confirmed hardware and near-term priorities
Ahmed confirms only an **ESP32 DevKit** is available. Exact variant is unconfirmed. Camera, vehicle and other sensors have not arrived. Do not open ports or flash based on this inventory statement.

Planned architecture from the outline, subject to confirming parts: ESP32-CAM video to laptop; ESP32 DevKit sensor hub for TF-Luna, two HC-SR04, two MPU6050 and OLED, with vehicle motor interface. Board versions, available parts, driver, supply and wiring must be checked. YOLO inference runs on the laptop; the current DevKit is not assumed to provide camera capture or run the YOLO checkpoints.

Immediate deliverables:
- **Before Sunday 2026-11-22:** adjustable preliminary pod CAD with labelled assumptions, component envelopes, sensor angles, adjustable mounting and wiring/access provisions. Not manufacturing-ready until actual vehicle and component measurements are confirmed and approved.
- **By Sunday 2026-11-22:** prepare firmware source for the actual DevKit role, build configuration/dependencies, provisional I/O map, setup instructions and required-parts list. Hardware verification remains blocked until board identity, availability and authorization are established. No simulated result may be labelled a physical pass.
- Build software integration layers now using existing permitted video or synthetic inputs. Do not postpone hardware preparation until A1 is achieved; provisional integration does not waive final A1.

These are commitments to work toward, not statements that delivery has already happened. If prerequisites prevent verification or the deadline, report the blocker and options promptly.

## Work stages and gates
Each stage records objective, prerequisites, outputs, acceptance tests, evidence, approvals and remaining blockers. Advance automatically when the gate passes, subject to action-specific approval.

| Stage | Work and outputs | Gate / dependencies |
|---|---|---|
| S0 — Inventory and requirements | Reconcile current code, files, jobs, hardware availability and requirement matrix; identify exact board variant | Verified baseline; missing measurements explicitly marked |
| S1 — Immediate design and firmware preparation | Preliminary parameterized CAD, sensor layout, provisional electrical/I/O design, DevKit firmware/build instructions and parts list | Reviewable files; software checks as available; no claim of fabrication or hardware validation |
| S2 — Vision integration | Reuse existing CombinedDetector; shared frame identity/timestamp, namespaced detections, unified schema, modular tracking/fusion interfaces, logging and visualization | Both detectors process the same permitted frames; integration tests; timings and limitations recorded |
| S3 — Component bring-up | Confirm delivered parts and dimensions; refine CAD/wiring; test each component and communication separately | Owner-authorized hardware checks and logged results; inventory updated |
| S4 — Calibration and synchronization | Camera calibration, sensor-to-camera/vehicle geometry, beam alignment, clocks and timestamps, delay/data-age handling | Limits proposed after inventory and approved before implementation/evaluation; measured evidence |
| S5 — Tracking, fusion and vehicle decisions | Tracking; IMU classifier; association of detections/ranges; SAFE/WARNING/STOP; OLED/logging; drive/stop and loss handling | Agreed scenarios and faults pass; hardware evidence required for physical behavior |
| S6 — Integrated validation and refinement | Light/speed/angle matrix, latency/throughput, distance error, stop response, mechanics/electrics and stopping-distance model | Mandatory criteria individually verified; defects resolved; blocked criteria reported |
| S7 — Final evaluation and delivery | Freeze final model/protocol; approved independent test; complete requirement evidence, reports, demonstration and operating instructions | All mandatory gates pass, or scope changes are explicitly approved; no silent partial completion |

S1 and S2 can progress independently where prerequisites allow. An unverified required stage is not 'passed' merely to advance the schedule.

## Parallel AI improvement track
Audit current evidence and failure cases on validation; inspect training bottlenecks and time-saving possibilities; propose controlled experiments with expected resource costs and acceptance rules. Obtain training/data-change approval, run under the agreed execution procedure, then compare validation results. Preserve test independence. Improving AI runs in parallel with feasible hardware preparation and does not block the preliminary CAD/firmware work.

Current historical distinction: `card_C_11n_paper_s0` PAPERTEST mAP50 0.967 is from random-frame splitting. `card_C_11n_tgt_s0` place-held-out CARDVAL mAP50 is approximately 0.738 (pothole 0.750, bump 0.726). Neither demonstrates achievement of A1 on a new independent test. Sources: `runs/card_C_11n_paper_s0_PAPERTEST.txt`, `runs/card_C_11n_tgt_s0_CARDVAL.txt`.

## Continuous duties
- Follow the start/end/checkpoint protocol in AGENTS; preserve append-only history and test-use ledger.
- Inventory and propose cleanup regularly; deletion is never automatic.
- Package each week's work in `deliverables/supervisor/YYYY-MM-DD/` for Ahmed's manual Drive upload.
- Update confirmed hardware, dimensions, milestones and blocked requirements from evidence and owner decisions; do not carry old dates forward as promises.
- On failure, present alternatives and wait for approval before changing approach.

## Source and decision provenance
The scope was extracted from the saved outline text at `archive/work_2026-11-17/extracts/outline.txt`, historical AI instructions, current code and result files, then reviewed with Ahmed. This conversation explicitly upgrades per-class AP50 >=90%, IMU accuracy >=85%, tracking, latency <=300 ms p95, >=5 FPS, distance error <=6 cm and <=1 s loss-stop to mandatory requirements. It also prioritizes near-term hardware preparation and preliminary CAD. Historical weaker targets do not override these decisions.
