"""One printable file: MEETING_2026-12-03/GP36_Week_Review_2026-12-03_PRINT.pdf (Claude chat, 2026-12-03).
Cover + contents, then the existing PDFs unchanged (merged), page numbers stamped at the bottom."""
import io, os
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
M = "MEETING_2026-12-03"
parts = [("Meeting agenda, status and decisions", f"{M}/00_START_HERE.pdf"),
         ("Progress review - Part A (since 29/11) and Part B (23-29/11)", f"{M}/01_Progress_Review_2026-12-03.pdf"),
         ("CAD v5.3 explained", f"{M}/02_CAD_v5_3/CAD_v5_3_Explained.pdf"),
         ("FEA review v2 (tower and adapter plate)", f"{M}/03_FEA/FEA_Review_v2_2026-12-03.pdf"),
         ("Control model summary (MATLAB / Simulink / Stateflow)", f"{M}/04_Control_MATLAB_Simulink/CONTROL_SUMMARY.pdf"),
         ("Likely questions and short answers", f"{M}/06_Likely_questions.pdf")]
counts = [len(PdfReader(p).pages) for _, p in parts]
COVER = 1
starts, s = [], COVER + 1
for c in counts: starts.append(s); s += c
total = s - 1
ss = getSampleStyleSheet()
T = ParagraphStyle("t", parent=ss["Title"], fontSize=20, leading=24)
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=10.5, leading=14)
S = ParagraphStyle("s", parent=B, fontSize=8.5, leading=11, textColor=colors.HexColor("#444444"))
rows = [["#", "Section", "Pages"]] + [[str(i + 1), n, f"{starts[i]}-{starts[i] + counts[i] - 1}"] for i, (n, _) in enumerate(parts)]
t = Table(rows, colWidths=[10 * mm, 125 * mm, 25 * mm])
t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0")),
                       ("FONTSIZE", (0, 0), (-1, -1), 10), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
cov = io.BytesIO()
SimpleDocTemplate(cov, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=30 * mm, bottomMargin=20 * mm, title="GP36 Week Review 2026-12-03").build([
    Paragraph("GP36 - Week Review", T), Spacer(1, 4),
    Paragraph("AI-Powered Multi-Modal Perception System for Autonomous Micro-Mobility Environmental Awareness", B), Spacer(1, 6),
    Paragraph("Ahmed Elreefy (UH ID 23022692)<br/>Supervisor: Dr. Peter Makeen<br/>Meeting: Thursday 3 December 2026<br/>Covers: 23 November - 3 December 2026", B),
    Spacer(1, 14), Paragraph("Contents", ss["Heading2"]), t, Spacer(1, 14),
    Paragraph("Status labels used in every section: <b>implemented</b> (software exists), <b>simulated / calculated</b> (results from models), "
              "<b>tested</b> (on hardware). The vehicles and most components have not been delivered, so no result in this review is a hardware "
              "result and no acceptance criterion (A1-A9) is claimed as passed. Nothing has been printed, flashed or tested on a vehicle.", S)])
w = PdfWriter()
for p in PdfReader(cov).pages: w.add_page(p)
for (n, p), st in zip(parts, starts):
    for pg in PdfReader(p).pages: w.add_page(pg)
    w.add_outline_item(n, st - 1)
for i, pg in enumerate(w.pages):
    W_, H_ = float(pg.mediabox.width), float(pg.mediabox.height)
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(W_, H_)); c.setFont("Helvetica", 7.5); c.setFillColor(colors.HexColor("#555555"))
    c.drawCentredString(W_ / 2, 6 * mm, f"GP36 Week Review - 03/12/2026 - Ahmed Elreefy - page {i + 1} / {total}"); c.save()
    pg.merge_page(PdfReader(io.BytesIO(buf.getvalue())).pages[0])
w.add_metadata({"/Title": "GP36 Week Review 2026-12-03"})
out = f"{M}/GP36_Week_Review_2026-12-03_PRINT.pdf"
with open(out, "wb") as fh: w.write(fh)
print(out, total, "pages", list(zip(starts, counts)))
