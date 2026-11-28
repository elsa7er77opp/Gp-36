# Stage 62 - Data candidates (searched 2026-11-23)

Searched: Roboflow Universe, Hugging Face, web (Kaggle, papers, repositories). Licence, size and classes are **as listed by the source** and unverified unless stated.

**Result: no candidate is approved for training.** No open dataset from a confirmed low or pod-like camera was found.

**Downloaded:** 120 sample images, 12,376,776 bytes, in `data/incoming_2026-11-23/` (cap 5 GB). Audit: `review/stage62/candidates/sample_audit.json`, contact sheets in the same folder.

**Limit of this audit:** public image URLs carry no boxes, so **label QA was not possible**. Samples are search-ranked, not random. A full export needs a Roboflow API key, which is not configured.

## Sampled
| Candidate | Listed licence | Images | Classes | 60-image audit | Decision |
|---|---|---|---|---|---|
| [Vilnius Potholes-Manholes-Speedbumps](https://universe.roboflow.com/vilnius-tech-tlkc/potholes-manholes-speedbumps) | CC BY 4.0 | 9,051 | pothole, manhole, speedbump | 0 dHash matches in CARD v4 train/val/test. Real dash-cam (hood visible), varied weather. Contains cartoon/synthetic frames and flat painted checker markings | **Shortlist #1**, mainly manholes as hard negatives. Needs full export, label QA, removal of synthetic frames, and a D1/D6 check on painted markings |
| [qiyuanrobot newdatasets](https://universe.roboflow.com/qiyuanrobot/newdatasets-paw9q) | Public Domain | 6,493 listed, 9,285 in image search | bottle, car, person, stain, speedbump | Few source photos repeated with rotation and pasted patches, black corners, stock-like images. 1 dHash match with CARD test (not inspected) | **Reject**: not independent scenes, licence provenance doubtful |

## Not sampled
| Candidate | Listed licence | Images | Note | Decision |
|---|---|---|---|---|
| [Data (work-vw866)](https://universe.roboflow.com/work-vw866/data-4as6w) | CC BY 4.0 | 6,226 | manhole, patching, potholes, SpeedBump | Shortlist #2 for hard negatives |
| [road_anomaly](https://universe.roboflow.com/project-qciml/road_anomaly) | CC BY 4.0 | 8,260 | RoadDamages, SpeedBump, UnsurfacedRoad | Hold: "RoadDamages" does not map to pothole |
| [depth-estimation (P16)](https://universe.roboflow.com/p16-81bkd/depth-estimation) | CC BY 4.0 | 10,000 | includes SpeedBump, RoadDamages | Hold: same mapping issue |
| [Otonom_Zorlu_Hava_Surusu](https://universe.roboflow.com/kevsers-workspace-d8njl/otonom_zorlu_hava_surusu) | CC BY 4.0 | 9,419 | pothole, speedbump, others | Hold: provenance unknown |
| [qiyuanrobot robot 2](https://universe.roboflow.com/qiyuanrobot/robot-2-a4iis) | Public Domain | 8,233 | includes speedbump | Hold: same owner as the rejected set |
| [Road Damage, Potholes/Cracks/Manholes (Kaggle)](https://www.kaggle.com/datasets/lorenzoarcioni/road-damage-dataset-potholes-cracks-and-manholes) | Conflicting in search results (MIT / CC BY / CC BY-NC-ND) | about 2,000 | pothole, crack, manhole | Hold until licence is read; page not readable by tool, Kaggle login not configured |

## Rejected
| Candidate | Reason |
|---|---|
| [roadmodels pothole_speedbump_dataset_v1](https://universe.roboflow.com/roadmodels/pothole_speedbump_dataset_v1) | No licence listed |
| [CETA](https://universe.roboflow.com/ceta-4f6e8/ceta-ikg6b) ([copy](https://universe.roboflow.com/master-workspace-u2b9j/ceta-q5ez5)) | Two near-identical copies with different licences (MIT, CC BY 4.0), provenance unclear |
| [final-msdyp](https://universe.roboflow.com/roadtraining/final-msdyp) | Class list contains export text, merged sources |
| [2ineddine/PotholeCrack2](https://hf.co/datasets/2ineddine/PotholeCrack2) | No licence, image column only |
| [BS Dataset](https://pmc.ncbi.nlm.nih.gov/articles/PMC13517836/) | Described as proprietary, not for public release |
| [FPNet speed-bump data](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11014273/) | On request only, licence not stated |

## Test-set note
The duplicate check read CARD v4 test image files to compute hashes, as approved for leakage checks. It used no labels, model or metric, so it is not a test evaluation and adds no row to `TEST_LEDGER.csv`.

## Class-mapping proposal (not applied)
`speedbump` -> speed_bump only after the D1/D6 check. `pothole` -> pothole. `manhole`, patching -> background (D5). Any other class -> ignore. Nothing was added to `configs/sources.yaml`.
