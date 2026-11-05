"""Render the project's report Markdown to PDF (optional ReportLab dependency)."""
from html import escape
from pathlib import Path
import re
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
    Spacer, Table, TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]


def inline(text):
    text = escape(text)
    return re.sub(r"`([^`]+)`", r'<font face="Courier">\1</font>', text)


def create_report(output):
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "ReportTitle", fontName="Helvetica-Bold", fontSize=25, leading=29,
        textColor=colors.HexColor("#16334b"), spaceAfter=12,
    ))
    styles.add(ParagraphStyle(
        "Section", fontName="Helvetica-Bold", fontSize=13, leading=17,
        textColor=colors.HexColor("#146b78"), spaceBefore=15, spaceAfter=7,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        "Subsection", parent=styles["Section"], fontSize=11, leading=14,
        spaceBefore=10,
    ))
    styles.add(ParagraphStyle(
        "ReportBody", fontName="Helvetica", fontSize=10, leading=14,
        textColor=colors.HexColor("#263744"), spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        "ReportBullet", parent=styles["ReportBody"], leftIndent=12,
        firstLineIndent=-8, spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        "Cell", parent=styles["ReportBody"], fontSize=9, leading=12,
        spaceAfter=0, alignment=TA_LEFT,
    ))
    styles.add(ParagraphStyle(
        "CodeBlock", fontName="Courier", fontSize=8, leading=12,
        leftIndent=8, spaceBefore=4, spaceAfter=10,
        backColor=colors.HexColor("#f0f4f6"), borderPadding=7,
    ))
    story = []
    lines = (ROOT / "PROJECT_REPORT.md").read_text(encoding="utf-8").splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        if line.startswith("```"):
            code = []
            index += 1
            while index < len(lines) and not lines[index].startswith("```"):
                code.append(lines[index])
                index += 1
            story.append(Preformatted("\n".join(code), styles["CodeBlock"]))
        elif line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), styles["ReportTitle"]))
            story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#18a6a0")))
            story.append(Spacer(1, 5 * mm))
        elif line.startswith("## "):
            if line.startswith(("## 3.", "## 6.", "## 8.")):
                story.append(PageBreak())
            story.append(Paragraph(inline(line[3:]), styles["Section"]))
        elif line.startswith("### "):
            if line == "### Complexity":
                story.append(PageBreak())
            story.append(Paragraph(inline(line[4:]), styles["Subsection"]))
        elif line.startswith("|"):
            rows = []
            while index < len(lines) and lines[index].startswith("|"):
                cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                    rows.append([Paragraph(inline(cell), styles["Cell"]) for cell in cells])
                index += 1
            table = Table(rows, colWidths=[52 * mm, 118 * mm], repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dcecef")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6f8")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#91b1bb")),
            ]))
            story.append(table)
            story.append(Spacer(1, 3 * mm))
            continue
        elif line.startswith("- "):
            paragraph = [line[2:]]
            index += 1
            while index < len(lines) and lines[index].startswith("  "):
                paragraph.append(lines[index].strip())
                index += 1
            story.append(Paragraph("- " + inline(" ".join(paragraph)), styles["ReportBullet"]))
            continue
        else:
            paragraph = [line.strip()]
            index += 1
            while index < len(lines) and lines[index].strip() and not lines[index].startswith(("#", "|", "```", "- ")):
                paragraph.append(lines[index].strip())
                index += 1
            story.append(Paragraph(inline(" ".join(paragraph)), styles["ReportBody"]))
            continue
        index += 1

    def page_decoration(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d7e0e5"))
        canvas.line(20 * mm, 17 * mm, 190 * mm, 17 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#627682"))
        canvas.drawString(20 * mm, 12 * mm, "Delhi Metro Navigation System | Technical report")
        canvas.drawRightString(190 * mm, 12 * mm, str(document.page))
        canvas.restoreState()

    output.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(output), pagesize=(210 * mm, 297 * mm),
        rightMargin=20 * mm, leftMargin=20 * mm, topMargin=18 * mm,
        bottomMargin=24 * mm, title="Delhi Metro Navigation System - Technical Report",
        author="MetroApp project",
    )
    document.build(story, onFirstPage=page_decoration, onLaterPages=page_decoration)
    print(output)


if __name__ == "__main__":
    create_report(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "PROJECT_REPORT.pdf")
