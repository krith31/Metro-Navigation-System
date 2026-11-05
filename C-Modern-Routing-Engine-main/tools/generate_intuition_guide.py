"""Build the eight-page conceptual guide; ReportLab is a documentation dependency."""
from html import escape
from io import BytesIO
from pathlib import Path
import json
import re

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Flowable, Frame, Paragraph, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "output/pdf/metro_route_planner_intuition.md"
OUTPUT = ROOT / "output/pdf/metro_route_planner_intuition.pdf"
QA_OUTPUT = ROOT / "tmp/pdfs/intuition-layout.json"
PAGE_WIDTH, PAGE_HEIGHT = 210 * mm, 297 * mm
LEFT = 17.5 * mm
WIDTH = PAGE_WIDTH - 2 * LEFT
BOTTOM = 18 * mm
TOP = PAGE_HEIGHT - 19 * mm
HEIGHT = TOP - BOTTOM

INK = colors.HexColor("#172e43")
TEAL = colors.HexColor("#147785")
BODY = colors.HexColor("#253744")
MUTED = colors.HexColor("#536b79")
LINE = colors.HexColor("#c4d4dc")
PALE = colors.HexColor("#edf5f7")
ROW = colors.HexColor("#f4f7f9")


def inline(text):
    text = escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)


def arrow(pdf, x1, y1, x2, y2, color=TEAL):
    from math import atan2, cos, sin
    pdf.setStrokeColor(color)
    pdf.setLineWidth(1.1)
    pdf.line(x1, y1, x2, y2)
    angle = atan2(y2 - y1, x2 - x1)
    for offset in (-0.48, 0.48):
        pdf.line(x2, y2, x2 - 4 * cos(angle + offset), y2 - 4 * sin(angle + offset))


class ConceptDiagram(Flowable):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.width = WIDTH
        self.height = {"execution": 104, "network": 99, "dfs": 74, "journey": 75}[kind]
        self.spaceBefore = 3
        self.spaceAfter = 6

    def wrap(self, avail_width, avail_height):
        return self.width, self.height

    def node(self, x, y, label, radius=11, active=False):
        pdf = self.canv
        pdf.setFillColor(PALE if active else colors.white)
        pdf.setStrokeColor(TEAL if active else LINE)
        pdf.setLineWidth(1)
        pdf.circle(x, y, radius, stroke=1, fill=1)
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawCentredString(x, y - 3.4, label)

    def draw(self):
        pdf = self.canv
        pdf.saveState()
        pdf.setFont("Helvetica", 9)
        pdf.setFillColor(INK)
        if self.kind == "execution":
            box_width = 152
            positions = [0, (WIDTH - box_width) / 2, WIDTH - box_width]
            labels = [
                ("1  Create MetroSystem", "Application coordinator"),
                ("2  Load the network", "Graph: stations + edges"),
                ("3  Create RoutePlanner", "Give it a graph snapshot"),
                ("6  Build + display result", "Path and journey details"),
                ("5  Search saved graph", "Apply the chosen algorithm"),
                ("4  Read a route request", "Stations and preference"),
            ]
            for row in range(2):
                y = 63 if row == 0 else 8
                for col, x in enumerate(positions):
                    title, subtitle = labels[row * 3 + col]
                    pdf.setFillColor(PALE)
                    pdf.setStrokeColor(LINE)
                    pdf.roundRect(x, y, box_width, 32, 4, fill=1, stroke=1)
                    pdf.setFillColor(INK)
                    pdf.setFont("Helvetica-Bold", 9)
                    pdf.drawCentredString(x + box_width / 2, y + 20, title)
                    pdf.setFont("Helvetica", 8)
                    pdf.setFillColor(MUTED)
                    pdf.drawCentredString(x + box_width / 2, y + 8, subtitle)
            for col in (0, 1):
                arrow(pdf, positions[col] + box_width + 2, 79, positions[col + 1] - 2, 79)
                arrow(pdf, positions[col + 1] - 2, 24, positions[col] + box_width + 2, 24)
            middle = positions[2] + box_width / 2
            arrow(pdf, middle, 61, middle, 42)
        elif self.kind == "network":
            xs = [25 + i * (WIDTH - 50) / 4 for i in range(5)]
            y = 65
            pdf.setStrokeColor(TEAL)
            pdf.setLineWidth(1.7)
            for index, label in enumerate(("2 km", "3 km", "1.5 km", "4 km")):
                pdf.line(xs[index] + 12, y, xs[index + 1] - 12, y)
                pdf.setFont("Helvetica", 9)
                pdf.setFillColor(INK)
                pdf.drawCentredString((xs[index] + xs[index + 1]) / 2, y + 11, label)
            pdf.setStrokeColor(MUTED)
            pdf.setLineWidth(1)
            path = pdf.beginPath()
            path.moveTo(xs[0], y - 12)
            path.lineTo(xs[0], 19)
            path.lineTo(xs[-1], 19)
            path.lineTo(xs[-1], y - 12)
            pdf.drawPath(path)
            pdf.setFillColor(MUTED)
            pdf.setFont("Helvetica", 9)
            pdf.drawCentredString(WIDTH / 2, 4, "15 km direct connection")
            for x, label in zip(xs, "ABCDE"):
                self.node(x, y, label, 12, True)
        elif self.kind == "dfs":
            points = {"S": (WIDTH / 2, 62), "L": (WIDTH * .27, 37),
                      "R": (WIDTH * .73, 37), "X": (WIDTH * .27, 11),
                      "T": (WIDTH * .73, 11)}
            for first, second in (("S", "L"), ("L", "X"), ("S", "R"), ("R", "T")):
                pdf.setStrokeColor(TEAL if second in ("R", "T") else LINE)
                pdf.setLineWidth(1.4)
                pdf.line(*points[first], *points[second])
            for label, (x, y) in points.items():
                self.node(x, y, label, 10, label in ("S", "R", "T"))
            pdf.setFont("Helvetica", 9)
            pdf.setFillColor(MUTED)
            pdf.drawString(points["X"][0] + 17, 9, "dead end")
            pdf.drawString(points["T"][0] + 17, 9, "target")
        elif self.kind == "journey":
            box_width = 110
            xs = [0, (WIDTH - box_width) / 2, WIDTH - box_width]
            for index, (name, lines) in enumerate((
                ("New Delhi", "Yellow"), ("Rajiv Chowk", "Yellow / Blue"), ("Patel Chowk", "Yellow")
            )):
                pdf.setFillColor(PALE)
                pdf.setStrokeColor(LINE)
                pdf.roundRect(xs[index], 25, box_width, 30, 4, stroke=1, fill=1)
                pdf.setFillColor(INK)
                pdf.setFont("Helvetica-Bold", 9.5)
                pdf.drawCentredString(xs[index] + box_width / 2, 43, name)
                pdf.setFont("Helvetica", 8.5)
                pdf.setFillColor(MUTED)
                pdf.drawCentredString(xs[index] + box_width / 2, 31, lines)
            for index, distance in enumerate(("1.1 km", "1.3 km")):
                start, end = xs[index] + box_width + 3, xs[index + 1] - 3
                arrow(pdf, start, 40, end, 40)
                pdf.setFillColor(INK)
                pdf.setFont("Helvetica", 9)
                pdf.drawCentredString((start + end) / 2, 53, distance)
                pdf.setFillColor(MUTED)
                pdf.drawCentredString((start + end) / 2, 24, "2 min")
        pdf.restoreState()


def make_styles():
    base = dict(fontName="Helvetica", textColor=BODY, fontSize=10.1, leading=13.3)
    body = ParagraphStyle("Body", **base, spaceAfter=5)
    return {
        "body": body,
        "title": ParagraphStyle("Title", fontName="Helvetica-Bold", fontSize=21,
                                leading=25, textColor=INK, spaceAfter=6),
        "heading": ParagraphStyle("Heading", fontName="Helvetica-Bold", fontSize=18,
                                  leading=22, textColor=INK, spaceAfter=5),
        "subtitle": ParagraphStyle("Subtitle", fontName="Helvetica", fontSize=11,
                                   leading=14, textColor=MUTED, spaceAfter=9),
        "section": ParagraphStyle("Section", fontName="Helvetica-Bold", fontSize=10.9,
                                  leading=14, textColor=TEAL, spaceBefore=6, spaceAfter=4,
                                  keepWithNext=True),
        "quote": ParagraphStyle("Quote", parent=body, fontSize=9.8, leading=13,
                                textColor=INK, backColor=PALE, borderPadding=7,
                                leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=8),
        "cell": ParagraphStyle("Cell", parent=body, fontSize=9.2, leading=12,
                               spaceAfter=0),
        "table_header": ParagraphStyle("TableHeader", parent=body, fontName="Helvetica-Bold",
                                       fontSize=9.2, leading=12, spaceAfter=0, textColor=INK),
    }


def parse_page(text, number, styles):
    story = []
    lines = text.strip().splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), styles["title" if number == 1 else "heading"]))
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), styles["subtitle"]))
        elif line.startswith("### "):
            story.append(Paragraph(inline(line[4:]), styles["section"]))
        elif line.startswith("[diagram:"):
            story.append(ConceptDiagram(line[9:-1]))
        elif line.startswith("|"):
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                    style = styles["table_header"] if not rows else styles["cell"]
                    rows.append([Paragraph(inline(cell), style) for cell in cells])
                index += 1
            if number == 3:
                widths = [83, WIDTH - 217, 134]
            elif number == 5:
                widths = [83, WIDTH - 176, 93]
            elif number == 6:
                widths = [WIDTH - 116, 116]
            else:
                widths = [100, 87, WIDTH - 187]
            table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfeef1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 3 if number == 6 else 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3 if number == 6 else 4),
                ("LINEBELOW", (0, 0), (-1, 0), .7, LINE),
            ]))
            story.extend([table, Spacer(1, 6)])
            continue
        elif line.startswith("> "):
            story.append(Paragraph(inline(line[2:]), styles["quote"]))
        else:
            paragraph = [line]
            index += 1
            while index < len(lines) and lines[index].strip() and not lines[index].strip().startswith(("#", "|", "[diagram:", "> ")):
                paragraph.append(lines[index].strip())
                index += 1
            story.append(Paragraph(inline(" ".join(paragraph)), styles["body"]))
            continue
        index += 1
    return story


def decorate(pdf, number):
    pdf.saveState()
    pdf.setFillColor(TEAL)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(LEFT, PAGE_HEIGHT - 12 * mm, "METRO ROUTE PLANNER  /  INTUITION GUIDE")
    pdf.setStrokeColor(LINE)
    pdf.setLineWidth(.65)
    pdf.line(LEFT, PAGE_HEIGHT - 14 * mm, LEFT + WIDTH, PAGE_HEIGHT - 14 * mm)
    pdf.line(LEFT, 13 * mm, LEFT + WIDTH, 13 * mm)
    pdf.setFont("Helvetica", 8)
    pdf.setFillColor(MUTED)
    pdf.drawString(LEFT, 8.5 * mm, "Understand the objective. Justify the search. Explain the limits.")
    pdf.drawRightString(LEFT + WIDTH, 8.5 * mm, f"{number} / 8")
    pdf.restoreState()


def main():
    raw = SOURCE.read_text(encoding="utf-8")
    if any(ord(character) > 127 for character in raw):
        raise ValueError("Use ASCII punctuation in the teaching source.")
    pages = raw.split("<!-- PAGE -->")
    if len(pages) != 8:
        raise ValueError(f"Expected 8 authored pages, found {len(pages)}")
    styles = make_styles()
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=(PAGE_WIDTH, PAGE_HEIGHT), pageCompression=1)
    pdf.setTitle("Thinking Like a Route Planner - An Eight-Page Intuition Guide")
    pdf.setAuthor("Metro Route Planner learning project")
    pdf.setSubject("Conceptual reasoning, worked examples, correctness and interview preparation")
    stats = []
    overflow = []
    for number, page in enumerate(pages, 1):
        decorate(pdf, number)
        story = parse_page(page, number, styles)
        estimate = sum(item.wrap(WIDTH, 10000)[1] + item.getSpaceBefore() + item.getSpaceAfter() for item in story)
        frame = Frame(LEFT, BOTTOM, WIDTH, HEIGHT, leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0, id=f"page-{number}")
        frame.addFromList(story, pdf)
        words = len(re.findall(r"\b[\w'-]+\b", page))
        stats.append({"page": number, "words": words, "estimated_height": round(estimate, 1),
                      "available_height": round(HEIGHT, 1), "remaining_flowables": len(story)})
        if story:
            overflow.append(number)
        pdf.showPage()
    pdf.save()
    QA_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    QA_OUTPUT.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))
    if overflow:
        raise RuntimeError(f"Content overflows page(s): {overflow}. Revise before publishing.")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(stream.getvalue())
    print(f"Saved {OUTPUT} ({sum(item['words'] for item in stats)} source words)")


if __name__ == "__main__":
    main()
