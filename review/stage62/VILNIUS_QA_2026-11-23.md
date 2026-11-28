# Stage 62 - Vilnius v4 QA (2026-11-23)

**Verdict: blocked for training as exported.** 5,677 of 9,051 images are excluded by the leak rules. The 3,374 that remain have only 77 pothole boxes, and their speed-bump label meaning is not yet reviewed.

Label: tested (format, hashes, filter); visual review is a 108-image sample only. No model, training or test evaluation was run. No existing dataset was changed. CARD v4 and protected sets were used as hashes only.

## Source
Roboflow Universe `vilnius-tech-tlkc/potholes-manholes-speedbumps`, version 4, CC BY 4.0, YOLOv8 export, no augmentation. Archive 5,272,170,168 bytes. Evidence: `data/incoming_2026-11-23/rf_vilnius_full/download_report.json`.

## Format QA (`review/stage62/vilnius_qa/label_qa.json`)
| Roboflow split | Images | Empty labels | Pothole | Manhole | Speedbump |
|---|---:|---:|---:|---:|---:|
| train | 6,336 | 3,004 | 2,962 | 2,187 | 754 |
| valid | 1,358 | 620 | 632 | 502 | 152 |
| test | 1,357 | 645 | 750 | 434 | 147 |

- 0 missing labels, 0 malformed rows, 0 corrupt images, 0 exact duplicates inside the export.
- 48,069 near-duplicate pairs (dHash <= 4), of which 22,171 cross Roboflow splits. **The Roboflow valid and test splits are not independent and must not be used as evaluation sets.**

## Leak result
| Check | Result | Source |
|---|---:|---|
| Hits on CARD v4 train/val/test | 0 | `vilnius_qa/leak_card_v4.csv` |
| Hits on protected hashes | 1,998 (1,100 exact SHA-256) | `vilnius_qa/leak_protected.csv` |
| of which protected val / test / guard | 358 / 62 / 326 | same |
| of which r2 train | 1,252 | same |
| File names in the G00 GoPro family | 4,954 | same |

The protected hash file used is `review/old/new_data_r3/protected_hashes.npz` (read only). The earlier "0 dHash matches" note in `DATA_CANDIDATES.md` covered CARD v4 and a 120-image sample, so it does not clear the full export.

## After the filter (`vilnius_qa/filter_summary.json`, `filter_manifest.csv`)
| Status | Images |
|---|---:|
| Hash hit | 1,998 |
| GoPro family (name or 3680x2760) | 3,544 |
| Linked to an excluded image by dHash chain | 135 |
| **Kept** | **3,374** (769 with empty labels) |

Kept boxes: manhole 2,686, speedbump 840, pothole 77.

## Label meaning (visual sample, `vilnius_qa/sheet_*.jpg`, 36 train images per class)
- **Pothole:** the sample is dominated by the GoPro family, which the filter removes.
- **Speedbump:** the class includes painted crosswalk and checker markings and at least two synthetic frames. Some of these may be real raised crossings, which a thumbnail cannot settle.
- **Manhole:** looks consistent, but it is not a project class. Using it as a hard negative needs a dataset decision.

## Recommendation
1. Do not add the export to training.
2. Next: review the kept speedbump images against a written rule (raised bump yes; flat paint and synthetic no). Their median box size in the full export is 0.179 in train, close to the CARD val bump size (0.150), so they target the known scale gap. This has not been shown to improve AP.
3. Only after that review, propose one training run with its accept rule written first.
4. Backup if too few bumps survive: own pod footage with `OWN_DATA_PROTOCOL.md`.
5. Vilnius cannot fix pothole AP. Pothole work needs another source or own data.
