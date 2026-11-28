"""Stage 62 (L3) - download small public image samples of candidate datasets and audit them read-only.

Writes images ONLY to data/incoming_2026-11-23/<name>/sample/ (hard cap 5 GB total, this script stops at 200 MB).
Outputs: review/stage62/candidates/<name>_contact.jpg, review/stage62/candidates/sample_audit.json.
Near-duplicate check: 64-bit dHash, Hamming <= 6, against CARD v4 train/val/test image files (hash only: no model,
no labels, no metric, so this is not a test-set evaluation). Samples are search-ranked, not random.
Roboflow's public image URLs carry no boxes, so this sample CANNOT verify label quality.
Run: venv\\Scripts\\python.exe -I -B review\\stage62\\sample_candidates.py  (from the project root)
"""
import json, os, time, urllib.request
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(r"C:\Users\ahmed\Desktop\GP36_AI")
INCOMING = ROOT / "data" / "incoming_2026-11-23"
OUT = ROOT / "review" / "stage62" / "candidates"
CAP = 200 * 1024 * 1024
CANDS = {
    "rf_qiyuanrobot_newdatasets": ("Md8gqeGbGQZdMKdCRhBqOHFxjgx2", """cIvVidJ6XhgzK69s2nvM MdxQR1n6XgJVUJekoVIz eGuKbQ8Rfd8f0dDNYD64 6Wtz9V5KTdzdQ1vdcYTR yTOgdLLXRWmTQt99qEu6 5eGexVbZgy6sKI6jFLHO 8HQieA8rHl2Co4yhXz1l Uxz06HcuuyJuq0AlWYTl pLzPQiutyhqadXXrZTNh Grb4yjGFXU2SwlVnMOOy G4gzuotDCDOysVh7CqPe fIKhmjNTIT4bRGeD8kbH SxIpXCHatkyO3PTNNLMx TTDlMmVfWUUxQpgfARdh 8usPatu8MCaujKF3n8Id lHWBzOkEfV663UAYQV4s NhLKHXhShfkbC8Mg05N2 uP3e3yGOmHqjPTKJX3rR xnf32gMOCHsGaVqExOSc wqqPOJxCmvBOKhqX7uMg Uo9vZeY7MYelDaBtLR3y n406wIY9dWOksgRnEXM8 tpFDM8REYxVaYlAi3rwD XCKqbw9lTCzQddeIdwij f0xmJcOgxptvHkZj2PzI YKFxIGqiszHBSGNqURUh ERZXCJm3kzptpFPXtJRF 53kqP8hy5kAveESXMd67 KQEi84VDQ3mlVnokPHaW OPJCjBijaR3JyLjsRE3c OCjnWHGyQAPeDcM4Zvj0 kVraX8VO5JpwI5lvnqr2 fPVynS7ao2HLDmJ4hcyB A97uOpE0pBkHmhOOU5Cz zOAXQ72KC9P8VWX6iVf5 x4KeJfHILqyX6FV5JBAS 0MEv3iPswE1KzEcNyoQo LCD7lB5uOCAp3ObwHDr1 doCTKGUD6LbwB8Jl0NeR pZ2AT5H6NDvc57PPZ9vS sUl0ZWQqwBDFgUYJdHAB qZLGklFZlSctXPm3vDFz Ha4ysJwUl4ZK1MBiwQfv WVfyt1pet76O11BRJeEY Vp2QFlfXmP8dyWxYpxs0 TZMkvzcMQTJBwmN2ps7l Nv7QwMOAwp8JZsip0HmD zqTkOBMBrN4dDTLYdTvI bqJ2r2BDNigT8FOxhY8N Pp3e4zcrAuU2SoZtbbjN ClICLOaAZoYgZuhKzcGr JVY9aXcIBTl9tMHFxYXG QVD0JXqNpxy1vfq6YIlh DRrDX75Ct8bF7Ojcu9Rk cwy7bDUGPumzj7JsM9gl 7FBWREc4AfWoJ92DAvTp gfAEYV7MFVJJm1DPNdHv Otd250czpUkUdNmUXIfI KTgPmFEa0l8DZ251CGdR yd5HzwgwcmBxq97J1f0F"""),
    "rf_vilnius_potholes_manholes_speedbumps": ("RqjLOhRUE8NGhHuuCyGK77OOtgj1", """uzDHYcChdErWUlajecj0 h1LMLa2chYvHSs4YDUNl 5omnBN8EUYTStsVzvkta X3IDFLUR6Ns5ILw6ah37 UsQOCmRrZzv4fd8ouMfD GrAP48GTWTZSFDobsyB1 Dx190b8JgQNcEJpj7GjX RvY78GcY7XY4AArQ6zfA 9nQrxebF0RiN6cstMrT3 3cuHMVGPMCahkjj8q5QG iAXq1PATrQdfmuu2MGUo I0kxfnLK9FR4cD9SYurt ynfBEe06xIGKOsUF0Zhc QL6exDZzNqhG2L31fEVh dCbgl5NWvAJHm77Qjycn Xl0q868JrLqaf76ILsLr nIZQrH4rUyvjFLN4NWkO u99kYwGZ2ptoV6EYbbhn q5QbBKKzQ9fnRl9RKFid TKjBLA7s52zFrea2KeoO RiZJOsMl7dLHBSuXjwrP InjOSU3fHg8ljsY0uc3c So54cKifejl6IAvHpHdd 4upIKAh44HYPQ0mdwZxi 8BxcxeFNDqpMZJCyrdKy JzWFtfPn6SHvhsZtAy5A 40Jf8TXpDaR4SK4NvigS Rd65U9GBClwrbSPyKHMo ayxd6pNTvUjvYhxv5IMe 34zgYw3qtkT46Bu3chQG L75P4WYbSdbA4Mci0aS9 JLjJwrp3drfkDBwn5ylb D7x9frQzeDLBIdkuLCaz urw7molHlLU14tmZJVIY dRT4iRtzZfIRhVMbkkkt 2y7IvbgTgG5GDfB4Crwh dZG4S0g7fja5vj7SjOzY AcuNAPhrVpAkcErHHyAC oIDGvGTDME8VNkPdtzPU 5ywYIumxUE4Tbn0gEVbs xA77FmGtFtyMNNMr2QKu Q95fqGeEnxV2aPYR4gp7 45jmgA3XE5LaaBoIljJN TFhVv0vxzF9uLJVcKSGG SwvYk35WFxMCaEYKTxTT cc5iEPyGdcjqbufl58CM q8pysnxrjXAVYlRany2m DaJQ0jplfxNs06Bo4sp5 Vu1ZBADElyCXwsvDH5zq g8khUCtFNsvnBuO5qRKH HW9SR1iJvluOYBIxkKbu JNaIS8In0XiQaexL1Opl TQbihEavzjqkTvBGSVvn 7Lh2EBNmXlfdD915HnAo kS5niASGch6h1xGrdqya HwzCPanyHbtXCZVdJv7A M2YWaD8HI7SZtT4juUru vVXKpJRgbn8hMHTgPZpJ 6FNec72kXrr2kA4dnGJB WCe1Sj75AvhFVEdkunbk"""),
}


def dhash(path):
    g = cv2.imread(str(path), cv2.IMREAD_REDUCED_GRAYSCALE_4)
    if g is None:
        return None
    s = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
    bits = (s[:, 1:] > s[:, :-1]).flatten()
    return int(np.packbits(bits).tobytes().hex(), 16)


def fetch(owner, i, dest):
    req = urllib.request.Request(f"https://source.roboflow.com/{owner}/{i}/original.jpg", headers={"User-Agent": "dataset-audit/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = r.read(15 * 1024 * 1024 + 1)
    if len(data) > 15 * 1024 * 1024:
        raise ValueError("file too large")
    tmp = dest.with_suffix(".part")
    tmp.write_bytes(data)
    with Image.open(tmp) as im:
        im.verify()
    tmp.rename(dest)
    return len(data)


def sheet(paths, out):
    tiles = []
    for p in paths[:60]:
        im = cv2.imread(str(p))
        if im is not None:
            tiles.append(cv2.resize(im, (213, 160)))
    while len(tiles) % 10:
        tiles.append(np.zeros((160, 213, 3), np.uint8))
    cv2.imwrite(str(out), np.vstack([np.hstack(tiles[k:k + 10]) for k in range(0, len(tiles), 10)]), [cv2.IMWRITE_JPEG_QUALITY, 80])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rep, total = {}, 0
    files = {}
    for name, (owner, ids) in CANDS.items():
        d = INCOMING / name / "sample"
        d.mkdir(parents=True, exist_ok=True)
        ok, bad = [], []
        for i in ids.split():
            dest = d / f"{i}.jpg"
            if dest.exists():
                ok.append(dest); total += dest.stat().st_size; continue
            if total > CAP:
                bad.append((i, "cap reached")); continue
            try:
                total += fetch(owner, i, dest); ok.append(dest)
            except Exception as e:
                bad.append((i, type(e).__name__))
            time.sleep(.15)
        files[name] = ok
        sizes = []
        for p in ok:
            with Image.open(p) as im:
                sizes.append(im.size)
        uniq, cnt = np.unique(np.array(sizes), axis=0, return_counts=True) if sizes else ([], [])
        sheet(ok, OUT / f"{name}_contact.jpg")
        rep[name] = {"requested": len(ids.split()), "downloaded": len(ok), "failed": bad, "bytes": sum(p.stat().st_size for p in ok),
                     "image_sizes": {f"{int(u[0])}x{int(u[1])}": int(c) for u, c in zip(uniq, cnt)}}
    t0 = time.time()
    card, unread = {}, 0
    for split in ("train", "val", "test"):
        arr = []
        for p in (ROOT / "data" / "road_hazards_card_v4" / "images" / split).iterdir():
            h = dhash(p)
            if h is None:
                unread += 1
            else:
                arr.append(h)
        card[split] = np.array(arr, dtype=np.uint64)
    for name, ok in files.items():
        hits = {s: 0 for s in card}
        for p in ok:
            h = dhash(p)
            if h is None:
                continue
            for s, a in card.items():
                x = np.bitwise_xor(a, np.uint64(h))
                dist = np.unpackbits(x.astype(">u8").view(np.uint8).reshape(-1, 8), axis=1).sum(1)
                hits[s] += int((dist <= 6).any())
        rep[name]["sample_images_with_dhash64_le6_match_in_CARD_v4"] = hits
    rep["card_v4_hashed"] = {s: int(len(a)) for s, a in card.items()}
    rep["card_v4_unreadable"] = unread
    rep["hash_seconds"] = round(time.time() - t0, 1)
    p = OUT / "sample_audit.json"
    if p.exists():
        p = OUT / f"sample_audit_{time.strftime('%H%M%S')}.json"
    json.dump(rep, open(p, "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
