# Stage 62 - Open data search, round 2 (2026-11-23)

**Result: two candidates are worth downloading for QA. None is approved for training.** Nothing was downloaded in this round. Hash leak checks and label QA have not been run on these candidates.

Sources searched: Roboflow Universe, Hugging Face, Zenodo, and the web. Licence, size and version facts come from the Roboflow API or Zenodo record metadata. Paper facts come from the linked papers. Visual notes come from the first screens of each public browse page, so they are a small, non-random sample.

## Recommended
| Rank | Dataset | Target | Licence | Images and boxes | Download | Why |
|---|---|---|---|---|---:|---|
| 1 | [Speed Bump Detection v15](https://universe.roboflow.com/speed-bump-detection/speed-bump-detection-se0eh/dataset/15) | speed_bump | CC BY 4.0 | 1,692 images; Speed-Bump 1,216, Rumble Strip 985 | 110,752,758 bytes | No augmentation. Road-view video frames; file names do not match known protected families in the viewed sample |
| 2 | [HRP4K](https://doi.org/10.5281/zenodo.17522874) ([paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13328687/)) | pothole and hazard-free road | CC BY 4.0 | 6,003 images (4,003 with potholes, 2,000 without); 7,217 pothole boxes | 8,659,158,643 bytes | Author-collected in Zhejiang, 170 positive video clips, video-level grouping. Camera height 1.55-1.70 m |

### Risks to check before use
- **Speed Bump Detection:** frames are likely from few videos and places, so group by video before any split. `Rumble Strip` will not be mapped to speed_bump without review. Raised versus painted still needs the written rule.
- **HRP4K:** it has no speed bumps, and its camera is much higher than the pod. E2 showed that adding hazard-free images can lower pothole AP on CARD val, so negatives must be added as a separate experiment.

## Hold
| Dataset | Facts | Reason |
|---|---|---|
| [IRD-Dataset](https://doi.org/10.5281/zenodo.21370736) ([paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13594960)) | CC BY 4.0, 4,352 images, 20,907,703,150 bytes. Mobile source: 363 SpeedBump and 256 pothole boxes, about 1 m high | The Mobile camera is perpendicular to the target or at a slight angle, so it may not match a forward road view. Mobile images are 8,645,394,939 bytes |
| [Data (work-vw866)](https://universe.roboflow.com/work-vw866/data-4as6w) | CC BY 4.0, 6,226 images, SpeedBump 594, Potholes 778 | Not visually checked in this round |

## Rejected
| Dataset | Reason |
|---|---|
| [Road Anomalies (Qassim)](https://universe.roboflow.com/qassim-university-km0xb/road-anomalies-3iuzx) | Viewed images are mosaics and include `Image000xx`, `MVI_15xx` and `speedbreakerrefinedone` names, which are known families in `tools/leak_check.py` |
| [speed-unmarked-bumb](https://universe.roboflow.com/pothole-detection-1nczj/speed-unmarked-bumb) | Viewed images include `Image00xxx` and `MVI_15xx` |
| [Speed Bump (Road Safety)](https://universe.roboflow.com/road-safety/speed-bump-tonyt) | Viewed images include `Image00177`, `SpeedBreaker-1281-`, stock-style product photos and crosswalks |
| Hugging Face search results | No suitable speed-bump dataset. The pothole repositories found were small or had no licence listed |

## Proposed next step (needs approval)
Download only ranks 1 and 2 into new folders under `data/incoming_2026-11-23/`, with an added allowance of 18 GB for the archives and extracted files. Run the same QA as Vilnius: format, duplicates, CARD v4 and protected hash checks, sequence grouping, and label meaning. No training is included.
