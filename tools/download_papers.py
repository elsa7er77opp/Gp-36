"""Download the GP36 papers into PROJECT_FILES/02_Papers (runs on Windows with normal internet).
Never overwrites: a file that already exists is skipped. Writes download_report.txt with OK / FAILED per paper.
A download only counts if the file really is a PDF (starts with %PDF)."""
import re, sys, time
from pathlib import Path
import requests

OUT = Path(__file__).resolve().parents[1] / "PROJECT_FILES" / "02_Papers"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36",
      "Accept": "application/pdf,text/html;q=0.9,*/*;q=0.8"}
# (number, file name, list of candidate URLs tried in order)
PAPERS = [
    (1, "Yeong2021_Sensors_sensor_fusion_review", ["doi:10.3390/s21062140"]),
    (2, "Favelli2024_Sensors_fusion_distance", ["doi:10.3390/s24247895"]),
    (3, "Alai2024_MSSP_camera_LiDAR_micromobility", ["doi:10.1016/j.ymssp.2023.110891"]),
    (4, "Dai2024_Electronics_YOLOv8_LiDAR", ["doi:10.3390/electronics13122250"]),
    (5, "Barua2025_Vehicles_multimodal_falling_humans", ["doi:10.3390/vehicles7040149"]),
    (6, "Zheng2025_arXiv_escooter_obstacle_detection", ["https://arxiv.org/pdf/2504.03171"]),
    (7, "Hassanin2025_arXiv_autonomous_riding_review", ["https://arxiv.org/pdf/2507.11852"]),
    (8, "AkhaviZadegan2024_Sensors_DELTA", ["doi:10.3390/s24123863"]),
    (9, "Strasser2024_IFAC_escooter_ultrasonic_safety_filter", ["doi:10.1016/j.ifacol.2024.07.313"]),
    (10, "Jang2023_Sensors_escooter_AI_safety", ["doi:10.3390/s23229181"]),
    (11, "Chen2024_arXiv_ScooterDet", ["https://arxiv.org/pdf/2405.03039"]),
    (12, "Liang2025_arXiv_SBP-YOLO", ["https://arxiv.org/pdf/2508.01339"]),
    (13, "Shen2025_Sensors_uneven_road_review", ["doi:10.3390/s25185884"]),
    (14, "ArceSaenz2025_SciRep_IMU_road_surface", []),
    (15, "Wang2023_WEVJ_vibration_image_terrain", ["doi:10.3390/wevj14080214"]),
    (16, "deLimaCosta2026_arXiv_camera_IMU_road_surface", ["https://arxiv.org/pdf/2601.20847"]),
    (17, "Elazab2026_CVPR_CARD_dataset", ["https://arxiv.org/pdf/2605.05014"]),
    (18, "Aniobi2024_Preprints_ESP32CAM_ultrasonic_YOLOv8", ["https://www.preprints.org/manuscript/202411.0611/v1/download",
                                                         "https://www.preprints.org/manuscript/202411.0611"]),
    (19, "Alqahtani2024_arXiv_edge_object_detection", ["https://arxiv.org/pdf/2409.16808"]),
    (22, "Peralta-Lopez2023_ApplSci_speed_bump_pothole_ZED", ["doi:10.3390/app13148349"]),
    (23, "Arya2022_arXiv_RDD2022_dataset", ["https://arxiv.org/pdf/2209.08538"]),
    (24, "Liu2024_Sensors_indoor_robot_sensing_review", ["doi:10.3390/s24041222"]),
    (25, "Wang2025_Sensors_multisensor_fusion_survey", ["doi:10.3390/s25092794"]),
    (26, "Tushe2025_arXiv_delivery_robot_pedestrians", ["https://arxiv.org/pdf/2508.03541"]),
]


def is_pdf(b):
    return b[:5] == b"%PDF-"


def candidates(u, s):
    if not u.startswith("doi:"):
        return [u]
    doi = u[4:]
    out = []
    if doi.startswith("10.3390/"):              # MDPI: the article page + /pdf
        try:
            r = s.get("https://doi.org/" + doi, headers=UA, timeout=30, allow_redirects=True)
            base = r.url.split("?")[0].rstrip("/")
            out.append(base + "/pdf")
            m = re.search(r'href="([^"]+/pdf[^"]*)"', r.text)
            if m:
                out.append(requests.compat.urljoin(base, m.group(1)))
        except requests.RequestException:
            pass
    out.append("https://doi.org/" + doi)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    lines = []
    for n, name, urls in PAPERS:
        dst = OUT / f"{n:02d}_{name}.pdf"
        if dst.exists():
            lines.append(f"{n:02d} SKIP (already there) {dst.name}"); continue
        ok = False
        for u in urls:
            for c in candidates(u, s):
                try:
                    r = s.get(c, headers=UA, timeout=60, allow_redirects=True)
                    if r.status_code == 200 and is_pdf(r.content):
                        dst.write_bytes(r.content); ok = True
                        lines.append(f"{n:02d} OK   {dst.name}  ({len(r.content)//1024} KB)  from {c}"); break
                except requests.RequestException:
                    pass
                time.sleep(1)
            if ok:
                break
        if not ok:
            lines.append(f"{n:02d} FAILED {name}  -> download by hand (see 00_download_paper_links.html)")
        print(lines[-1], flush=True)
    rep = OUT / f"download_report_{time.strftime('%Y%m%d-%H%M%S')}.txt"
    rep.write_text("\n".join(lines), encoding="utf-8")
    print("\nreport:", rep)


if __name__ == "__main__":
    main()
