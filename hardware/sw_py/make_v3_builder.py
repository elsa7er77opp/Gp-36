# turns the copied build_fea_review_v3.py (= v2) into the v3 builder (run once)
p = r'C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\build_fea_review_v3.py'; s = open(p, encoding='utf-8').read()
def rep(a, b):
    global s
    assert a in s, a[:60]; s = s.replace(a, b)
rep('''"""Builds FEA_Review_v2 PDF (2026-12-03)''', '''"""Builds FEA_Review_v3 PDF (2026-12-08; v3 = v2 + full mesh refinement tower/plate + tower frequency study, Claude Code autorun 2026-12-07/08)
Mesh/frequency numbers are read directly from mesh_convergence.csv (rows followed by an INVALID marker skipped) and tower_frequency.csv.
v2 header follows:
Builds FEA_Review_v2 PDF (2026-12-03)''')
rep('''SCR, OUT = sys.argv[1], sys.argv[2]''', '''SCR, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
def read_mc():
    lines = open(os.path.join(HERE, "mesh_convergence.csv"), encoding="utf-8").read().splitlines()
    hdr = lines[0].split(","); out = []
    for i, l in enumerate(lines[1:], 1):
        if l.startswith("---"): continue
        if i + 1 < len(lines) and lines[i + 1].startswith("---") and "INVALID" in lines[i + 1]: continue
        out.append(dict(zip(hdr, l.split(","))))
    return out
MC = read_mc()
def mc(part, label):
    r = [x for x in MC if x["part"] == part and x["mesh_label"] == label]
    return r[-1]
TOWER_LABELS = [("default", "Default (max element 9.2 mm, UI mesh 2026-11-30)"), ("4mm", "Max element 4 mm (UI mesh)"),
                ("2mm", "Max element 2 mm (API, min 0.4 mm)"), ("1p5mm", "Max element 1.5 mm (API, min 0.3 mm)"),
                ("default_check", "Default re-made by API (check)")]
PLATE_LABELS = [("default", "Default (max element 10.3 mm)"), ("4mm", "Max element 4 mm (API, min 0.8 mm)"), ("2mm", "Max element 2 mm (API, min 0.4 mm)")]
FREQ = [l.split(",") for l in open(os.path.join(HERE, "tower_frequency.csv"), encoding="utf-8").read().splitlines() if l[:1].isdigit()]
def f3(x): return f"{float(x):.3f}"
def f4(x): return f"{float(x):.4f}"
def pct(a, b): return f"{(float(a) / float(b) - 1) * 100:+.1f} %"
def nodes(x): return f"{int(x):,}".replace(",", " ")
def make_chart(path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for k, (part, labs, col) in enumerate((("tower", ["default", "4mm", "2mm", "1p5mm"], "#1f5fa8"), ("plate", ["default", "4mm", "2mm"], "#b5501f"))):
        rows = [mc(part, l) for l in labs]; n = [int(r["nodes"]) for r in rows]
        s_ = [float(r["vonMises_max_MPa"]) for r in rows]; u = [float(r["URES_max_mm"]) for r in rows]
        a = ax[k]; a.plot(n, s_, "o-", color=col, label="max von Mises (MPa)")
        for x, y, l in zip(n, s_, labs): a.annotate(l.replace("1p5", "1.5"), (x, y), textcoords="offset points", xytext=(4, 5), fontsize=8)
        a.set_xscale("log"); a.set_xlabel("nodes (log scale)"); a.set_ylabel("max von Mises (MPa)", color=col); a.grid(alpha=.3)
        b = a.twinx(); b.plot(n, u, "s--", color="grey", label="URES max (mm)"); b.set_ylabel("URES max (mm), grey dashed", color="grey")
        a.set_ylim(0, max(s_) * 1.25); b.set_ylim(0, max(u) * 1.25)
        a.set_title({"tower": "Tower, LC2 braking with cap", "plate": "Adapter plate, LC3 5 g down"}[part], fontsize=10)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)
CHART = os.path.join(HERE, "mesh_convergence_v3.png")
make_chart(CHART)
T = {l: mc("tower", l) for l, _ in TOWER_LABELS}; P = {l: mc("plate", l) for l, _ in PLATE_LABELS}''')
rep('"GP36 Pod v5.3 - FEA Review v2 (tower and adapter plate)"', '"GP36 Pod v5.3 - FEA Review v3 (tower and adapter plate)"')
rep('''linear static - 2026-12-03 (v1: 2026-11-29). "''', '''linear static and frequency - 2026-12-08 (v2: 2026-12-03, v1: 2026-11-29). "''')
rep('''      Paragraph("Changes since v1: (1)''', '''      Paragraph("Changes since v2: (1) full mesh-refinement study - tower 4 sizes, adapter plate 3 sizes (section 5); (2) the API meshing "
                "problem was found and fixed, so meshes are now made by script; (3) first natural-frequency study of the tower (section 5.3). "
                "Sections 1-4 and 6 are unchanged from v2 except the summary.", S),
      Paragraph("Changes in v2 (vs v1): (1)''')
rep('''      Paragraph("Both printed parts stay far below the PLA strength in every case.''', '''      tbl([["Finest mesh", "Case", "Max von Mises (MPa)", "FOS", "URES max (mm)", "Note"],
           ["Tower, 1.5 mm (" + nodes(T["1p5mm"]["nodes"]) + " nodes)", "LC2 with cap", f3(T["1p5mm"]["vonMises_max_MPa"]), T["1p5mm"]["FOS"], f4(T["1p5mm"]["URES_max_mm"]), "peak at a sharp corner, still rising (section 5)"],
           ["Plate, 2 mm (" + nodes(P["2mm"]["nodes"]) + " nodes)", "LC3 5 g", f3(P["2mm"]["vonMises_max_MPa"]), P["2mm"]["FOS"], f4(P["2mm"]["URES_max_mm"]), "converged within " + pct(P["2mm"]["vonMises_max_MPa"], P["default"]["vonMises_max_MPa"])]],
          [40, 22, 24, 12, 22, 60]), Spacer(1, 4),
      Paragraph("Mesh refinement (v3): the plate peak changes by only " + pct(P["2mm"]["vonMises_max_MPa"], P["default"]["vonMises_max_MPa"]) +
                " from the default to the 2 mm mesh. The tower peak keeps rising (" + f3(T["default"]["vonMises_max_MPa"]) + " -> " + f3(T["1p5mm"]["vonMises_max_MPa"]) +
                " MPa) because it sits on a sharp re-entrant corner, while its displacement settles; even the finest-mesh value gives FOS " + T["1p5mm"]["FOS"] +
                ". First tower natural frequency (bare tower, foot fixed): " + f"{float(FREQ[0][2]):.0f}" + " Hz.", B), Spacer(1, 3),
      Paragraph("v2 summary (default meshes): Both printed parts stay far below the PLA strength in every case.''')
rep('''"(Mesh &gt; Create Mesh) because the API mesh call hung twice; load setting''', '''"(Mesh &gt; Create Mesh) because the API mesh call hung twice [v3: cause found - the first argument of CreateMesh is the length unit (0 = mm), "
                "so the old call asked for 0.002 mm elements; since 2026-12-07 meshes are made by Python COM scripts in hardware/sw_py with the unit set correctly]; load setting''')
rep('''["Mesh", "solid tetrahedral, blended curvature-based; tower default 29 159 nodes (max 9.2 mm) and 4 mm 46 413 nodes; plate default 34 185 nodes", "see section 5"]''',
    '''["Mesh", "solid tetrahedral, blended curvature-based, 8 elements per circle, growth 1.4, high quality; results above on the default meshes "
                     "(tower 29 159 nodes, plate 34 185 nodes); refined meshes down to 1.5 mm (tower) and 2 mm (plate)", "see section 5"]''')
i = s.index('E += [PageBreak(), Paragraph("5. Mesh refinement check'); j = s.index('E += [Paragraph("6. Hand calculations"')
sec5 = open(r'C:\Users\ahmed\Desktop\GP36_AI\hardware\sw_py\v3_sec5.txt', encoding='utf-8').read()
s = s[:i] + sec5 + s[j:]
rep('''"- Mesh: only two tower meshes; 2 mm / 1.5 mm and the plate refinement still to run. Peak values at sharp corners/holes can rise with refinement.<br/>"''',
    '''"- Mesh: refinement done (section 5). The tower peak at the sharp gusset/foot corner is a singularity and is not a converged value; use the nominal hand-calc stress there.<br/>"
                "- Frequency study: bare tower only (no cap / sensor masses), fixed foot; not yet compared with measured vibration.<br/>"''')
rep('''"hand_calc_tower_v2.*, hand_calc_plate.*, screens/*.png. hardware/sw_macros: step2 ... step15 macros. PROJECT_LOG.md 2026-11-29 to 2026-12-03."''',
    '''"hand_calc_tower_v2.*, hand_calc_plate.*, screens/*.png (MC_* mesh study, FREQ_* modes), tower_frequency.csv (study TOWER_freq), autorun_sw.txt, AUTORUN_STATUS.md. "
                "hardware/sw_macros: step2 ... step15 macros; hardware/sw_py: Python COM scripts (mesh.py, run_case.py, freq.py, watch.py). PROJECT_LOG.md 2026-11-29 to 2026-12-08."''')
rep('title="GP36 FEA Review v2"', 'title="GP36 FEA Review v3"')
open(p, 'w', encoding='utf-8').write(s); print("builder v3 written")
