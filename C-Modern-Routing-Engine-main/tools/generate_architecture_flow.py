"""Create a two-page landscape architecture and algorithm-flow revision PDF."""
from html import escape
from io import BytesIO
from pathlib import Path
import json
import math

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Frame, Paragraph, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output/pdf/Metro_Route_Planner_Architecture_and_Flow.pdf"
WIDTH, HEIGHT = landscape(A4)
LEFT, RIGHT = 35, WIDTH - 35
CONTENT = RIGHT - LEFT
INK = colors.HexColor("#183247")
TEAL = colors.HexColor("#147785")
BODY = colors.HexColor("#283e4b")
MUTED = colors.HexColor("#526a78")
LINE = colors.HexColor("#becfd9")
PALE = colors.HexColor("#edf5f7")
GRAY = colors.HexColor("#f4f7f9")
STYLES = {
    "body": ParagraphStyle("Body", fontName="Helvetica", fontSize=9.6, leading=12.2,
                           textColor=BODY, spaceAfter=4),
    "small": ParagraphStyle("Small", fontName="Helvetica", fontSize=8.9, leading=11.3,
                            textColor=MUTED, spaceAfter=3),
    "section": ParagraphStyle("Section", fontName="Helvetica-Bold", fontSize=11.1,
                              leading=14, textColor=TEAL, spaceBefore=5, spaceAfter=4),
    "cell": ParagraphStyle("Cell", fontName="Helvetica", fontSize=9.1, leading=11.2,
                           textColor=BODY, spaceAfter=0),
    "cell_head": ParagraphStyle("CellHead", fontName="Helvetica-Bold", fontSize=9.1,
                                leading=11.2, textColor=INK, spaceAfter=0),
    "recall": ParagraphStyle("Recall", fontName="Helvetica", fontSize=9.3, leading=11.6,
                             textColor=BODY, spaceAfter=0),
}


def paragraph(text, style="body"):
    return Paragraph(text, STYLES[style])


def draw_paragraph(pdf, text, x, top, width, style="body"):
    item = paragraph(text, style)
    _, height = item.wrap(width, 10000)
    item.drawOn(pdf, x, top - height)
    return top - height


def heading(pdf, text, page):
    pdf.setFillColor(TEAL)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(LEFT, HEIGHT - 18, "METRO ROUTE PLANNER  /  ARCHITECTURE + FLOW")
    pdf.setStrokeColor(LINE)
    pdf.setLineWidth(.6)
    pdf.line(LEFT, HEIGHT - 24, RIGHT, HEIGHT - 24)
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 19)
    pdf.drawString(LEFT, HEIGHT - 48, text)
    pdf.setFont("Helvetica", 8)
    pdf.setFillColor(MUTED)
    pdf.drawString(LEFT, 16, "Source: current Graph, MetroSystem and RoutePlanner implementations; supplied A-E test graph.")
    pdf.drawRightString(RIGHT, 16, f"{page} / 2")
    pdf.setStrokeColor(LINE)
    pdf.line(LEFT, 28, RIGHT, 28)


def arrow(pdf, points, label=None, label_at=None, color=TEAL):
    pdf.setStrokeColor(color)
    pdf.setLineWidth(.95)
    path = pdf.beginPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    pdf.drawPath(path)
    x1, y1 = points[-2]
    x2, y2 = points[-1]
    angle = math.atan2(y2 - y1, x2 - x1)
    for delta in (-.48, .48):
        pdf.line(x2, y2, x2 - 3.8 * math.cos(angle + delta), y2 - 3.8 * math.sin(angle + delta))
    if label:
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 8)
        pdf.drawString(*label_at, label)


def node(pdf, x, y, width, height, lines, title=False, terminal=False):
    pdf.setFillColor(PALE if title or terminal else colors.white)
    pdf.setStrokeColor(TEAL if title or terminal else LINE)
    pdf.setLineWidth(.85)
    pdf.roundRect(x, y, width, height, 11 if terminal else 4, fill=1, stroke=1)
    leading = 10.5
    baseline = y + height / 2 + (len(lines) - 1) * leading / 2 - 3
    for index, line in enumerate(lines):
        font = "Helvetica-Bold" if index == 0 and title else "Helvetica"
        pdf.setFont(font, 9 if title else 8.9)
        pdf.setFillColor(INK)
        if pdf.stringWidth(line, font, 9 if title else 8.9) > width - 9:
            raise ValueError(f"Node label is too wide: {line}")
        pdf.drawCentredString(x + width / 2, baseline - index * leading, line)


def diamond(pdf, cx, cy, width, height, lines):
    path = pdf.beginPath()
    path.moveTo(cx, cy + height / 2)
    path.lineTo(cx + width / 2, cy)
    path.lineTo(cx, cy - height / 2)
    path.lineTo(cx - width / 2, cy)
    path.close()
    pdf.setFillColor(PALE)
    pdf.setStrokeColor(TEAL)
    pdf.setLineWidth(.85)
    pdf.drawPath(path, fill=1, stroke=1)
    baseline = cy + (len(lines) - 1) * 9.5 / 2 - 3
    pdf.setFont("Helvetica", 8.5)
    pdf.setFillColor(INK)
    for index, line in enumerate(lines):
        pdf.drawCentredString(cx, baseline - 9.5 * index, line)


def search_lane(pdf, cx, mode):
    left, right = cx - 93, cx + 93
    loop_x, found_x, fail_x = cx - 114, cx + 106, cx + 122
    initial = {
        "Dijkstra": ["4  Dijkstra: minimum distance", "Start cost 0; others unknown.", "Keep heap proposals + parents."],
        "BFS": ["4  BFS: minimum hops", "Queue start; mark it discovered.", "Keep visited stations + parents."],
        "DFS": ["4  DFS: find a path", "Push start frame; mark it visited.", "Keep branch progress + parents."],
    }
    node(pdf, left, 375, 186, 39, initial[mode], title=True)
    arrow(pdf, [(cx, 375), (cx, 360)])
    work_label = {"Dijkstra": "Heap has work?", "BFS": "Queue has work?", "DFS": "Stack has work?"}[mode]
    diamond(pdf, cx, 344, 130, 32, [work_label])
    arrow(pdf, [(cx + 65, 344), (fail_x, 344), (fail_x, 154)], "No: fail", (cx + 71, 349), MUTED)

    def repeat(from_points):
        arrow(pdf, from_points + [(loop_x, 366), (cx, 366), (cx, 360)])

    def success(cy):
        arrow(pdf, [(cx + 65, cy), (found_x, cy), (found_x, 169)], "Yes", (cx + 72, cy + 5))

    if mode == "Dijkstra":
        arrow(pdf, [(cx, 328), (cx, 317)], "Yes", (cx + 5, 320))
        node(pdf, left, 290, 186, 27, ["5  Take the cheapest total-cost proposal."])
        arrow(pdf, [(cx, 290), (cx, 283)])
        diamond(pdf, cx, 268, 130, 30, ["Stale proposal?"])
        repeat([(cx - 65, 268), (loop_x, 268)])
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 8)
        pdf.drawString(cx - 99, 274, "Yes: skip")
        arrow(pdf, [(cx, 253), (cx, 245)], "No", (cx + 5, 247))
        diamond(pdf, cx, 230, 130, 30, ["Destination?"])
        success(230)
        arrow(pdf, [(cx, 215), (cx, 207)], "No", (cx + 5, 208))
        node(pdf, left, 173, 186, 34,
             ["Check each neighbor: if total is better,", "replace cost + parent; queue proposal.", "Repeat after scanning neighbors."])
        repeat([(left, 190), (loop_x, 190)])
    elif mode == "BFS":
        arrow(pdf, [(cx, 328), (cx, 317)], "Yes", (cx + 5, 320))
        node(pdf, left, 290, 186, 27, ["5  Remove the oldest queued station."])
        arrow(pdf, [(cx, 290), (cx, 283)])
        diamond(pdf, cx, 268, 130, 30, ["Destination?"])
        success(268)
        arrow(pdf, [(cx, 253), (cx, 240)], "No", (cx + 5, 244))
        node(pdf, left, 203, 186, 37,
             ["For each undiscovered neighbor:", "mark discovered, remember parent,", "then enqueue. Repeat."])
        repeat([(left, 221), (loop_x, 221)])
        draw_paragraph(pdf, "<b>Order:</b> process one-hop stations before two-hop stations. First discovery fixes minimum hops.",
                       left, 193, 186, "small")
    else:
        arrow(pdf, [(cx, 328), (cx, 321)], "Yes", (cx + 5, 323))
        diamond(pdf, cx, 305, 130, 32, ["Top frame is", "destination?"])
        success(305)
        arrow(pdf, [(cx, 289), (cx, 278)], "No", (cx + 5, 282))
        diamond(pdf, cx, 262, 130, 32, ["Untried neighbor?"])
        arrow(pdf, [(cx - 65, 262), (cx - 49, 239)], "No", (cx - 88, 248))
        arrow(pdf, [(cx + 65, 262), (cx + 49, 239)], "Yes", (cx + 70, 248))
        node(pdf, cx - 93, 195, 88, 44, ["Pop exhausted", "frame; return to", "previous junction."])
        node(pdf, cx + 5, 195, 88, 44, ["Try next neighbor.", "If unvisited: mark,", "set parent, push."])
        arrow(pdf, [(cx - 49, 195), (cx - 49, 185), (loop_x, 185), (loop_x, 366), (cx, 366), (cx, 360)])
        arrow(pdf, [(cx + 49, 195), (cx + 49, 180), (loop_x, 180), (loop_x, 366), (cx, 366), (cx, 360)])


def first_page(pdf):
    heading(pdf, "Metro Route Planning: Dijkstra, BFS & DFS", 1)
    intro = (
        "Given two stations and a goal, search a stored network for a suitable path. "
        "Dijkstra minimizes distance, BFS minimizes connections travelled, and DFS finds a path by exploring deeply. "
        "Each mode remembers how stations were reached, then builds a readable journey. "
        "This is a 40-station teaching model with simplified connections and estimated costs. "
        "V counts stations; E counts undirected connections."
    )
    draw_paragraph(pdf, intro, LEFT, HEIGHT - 61, CONTENT)
    row_y = 451
    node(pdf, 35, row_y, 170, 32, ["1  Prepare Graph at startup", "Station metadata + weighted edges"], title=True, terminal=True)
    node(pdf, 223, row_y, 173, 32, ["2  Create RoutePlanner", "Own a searchable graph snapshot"], title=True)
    node(pdf, 414, row_y, 177, 32, ["3  MetroSystem reads input", "Source, destination and mode"], title=True)
    arrow(pdf, [(205, 467), (221, 467)])
    arrow(pdf, [(396, 467), (412, 467)])
    diamond(pdf, 686, 467, 148, 38, ["Both stations", "exist?"])
    arrow(pdf, [(591, 467), (610, 467)])
    arrow(pdf, [(760, 467), (817, 467), (817, 138), (807, 138)], "No", (770, 472), MUTED)
    arrow(pdf, [(686, 448), (686, 436), (151, 436), (151, 416)], "Yes: choose the requested search mode", (239, 440))
    arrow(pdf, [(412, 436), (412, 416)])
    arrow(pdf, [(673, 436), (673, 416)])
    for cx, mode in ((151, "Dijkstra"), (412, "BFS"), (673, "DFS")):
        search_lane(pdf, cx, mode)
    # Success paths and empty-work failures enter the same reporting stage
    # with different result status. Neither failure path reconstructs a route.
    for found_x in (257, 518, 779):
        arrow(pdf, [(found_x, 169), (found_x, 154)])
    node(pdf, LEFT, 125, CONTENT, 29,
         ["6  End search: build RouteResult, display it, then return to the menu",
          "Found: follow parents and sum leg costs; derive fare and line changes.  Failure: display no route."],
         title=True, terminal=True)
    draw_paragraph(pdf, "<b>Mental Model</b>", LEFT, 105, CONTENT, "section")
    draw_paragraph(pdf,
        "Prepare the map once; for each request, change <b>the rule for what to explore next</b>. "
        "Dijkstra chooses the cheapest pending total, BFS chooses the oldest waiting station, and DFS continues the latest branch. "
        "Parent links recover the journey. Time, demonstration fare and transfers describe that journey afterward.",
        LEFT, 85, CONTENT)
    draw_paragraph(pdf,
        "Comparison mode runs all three searches. Invalid or cancelled interface input returns to input/menu handling; "
        "the station-existence gate above represents the search API's endpoint check. Choose Exit at the menu to end the application.",
        LEFT, 55, CONTENT, "small")
    pdf.showPage()


def table(rows, widths):
    content = [[paragraph(escape(cell), "cell_head" if index == 0 else "cell") for cell in row]
               for index, row in enumerate(rows)]
    result = Table(content, colWidths=widths, repeatRows=1, hAlign="LEFT")
    result.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#deedf1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRAY]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LINEBELOW", (0, 0), (-1, 0), .7, LINE),
    ]))
    return result


def second_page(pdf):
    heading(pdf, "Reconstruct the stages. Defend the decisions.", 2)
    stages = [
        ["Stage", "What Happens", "Why It Matters", "Example"],
        ["1  Map", "Store stations and two-way weighted edges.", "A station name alone cannot define a journey.", "A-B: 2 km, 3 min."],
        ["2  Planner", "Give the planner an independent graph copy.", "Search uses a stable view; recreate after updates.", "40 stations, 41 connections."],
        ["3  Request", "Resolve names, choose a goal, check endpoints.", "Unknown stations must not become graph entries.", "Source A, destination E."],
        ["4  State", "Initialize pending work and predecessor records.", "Ordering must match the selected objective.", "Heap A:0; queue A; or frame A."],
        ["5  Search", "Take/inspect work; check target; expand or backtrack.", "Distances improve, BFS layers grow, DFS resumes branches.", "Dijkstra improves E:15 to E:10.5."],
        ["6  Result", "Recover path; sum distance/time; estimate fare/transfers.", "Return a path's metrics, or an explicit failed result.", "A-B-C-D-E: 10.5 km, 4 hops."],
    ]
    story = [paragraph("Stage Explanations", "section"), table(stages, [73, 230, 255, CONTENT - 558]), Spacer(1, 3)]
    story.append(paragraph("Mini Dry Run", "section"))
    story.append(paragraph(
        "<b>Input:</b> A to E. Edges in km: A-B 2, B-C 3, C-D 1.5, D-E 4, A-E 15. "
        "Start with A only; consider B before E among A's neighbors.", "body"))
    dry = [
        ["Point in the search", "Dijkstra: minimum total distance", "BFS: minimum connections"],
        ["Process A", "Pending B:2, E:15. E's first proposal is not final.", "Queue B, E. Both are one hop away."],
        ["Process B", "Discover C:5; pending C:5, E:15.", "Discover C at two hops; queue E, C."],
        ["Next decisions", "Take C, propose D:6.5; take D, improve E to 10.5.", "Remove E and stop at one hop; C is not processed."],
        ["Finish", "Remove E:10.5; recover A-B-C-D-E: four hops.", "Recover A-E: 15 km, one hop."],
    ]
    story.append(table(dry, [103, 341, CONTENT - 444]))
    story.append(paragraph(
        "<b>DFS contrast:</b> A-B-first reaches the four-hop path; A-E-first returns the 15 km edge. "
        "Its answer depends on neighbor order, so a short result on one run is not a guarantee.", "small"))
    story.append(paragraph("Why This Approach Works", "section"))
    reasoning = [
        "<b>Dijkstra:</b> non-negative remaining costs cannot make an unprocessed detour cheaper than the smallest current proposal.",
        "<b>BFS:</b> earlier hop layers are processed first; a shorter-hop route would already have discovered the station.",
        "<b>DFS:</b> remembered branch progress eventually explores the reachable component; visited information stops cycles.",
        "<b>All modes:</b> parent links use discovered edges; frontier exhaustion proves no path in the reachable component."
    ]
    story.append(paragraph("<br/>".join("- " + text for text in reasoning), "body"))
    story.append(paragraph("Interview Quick Recall", "section"))
    answers = [
        ("1  Main idea?", "Search one graph using an objective-specific next-step rule, then recover the path from predecessors."),
        ("2  Why this approach?", "Avoid enumerating every path. Heap ordering handles distance; a queue handles hop layers; a stack handles deep exploration."),
        ("3  What is maintained?", "Pending work and parents in all modes; best distances for Dijkstra, visited stations for BFS/DFS, branch progress for DFS."),
        ("4  Most important decision?", "Stop Dijkstra at the cheapest non-stale destination removal, not first discovery. BFS and DFS use their own target checks."),
        ("5  Time and space?", "Dijkstra: O((V+E) log V) time, O(V+E) search space with lazy heap. BFS/DFS: textbook O(V+E) time, O(V) extra space. Name-map lookups here add expected O(V log V + E) traversal work."),
        ("6  One edge case or limit?", "Same valid station: zero travel. Unknown/disconnected: no route. Estimates and compressed edges limit real-travel accuracy; negative distances are rejected."),
    ]
    recall_rows = []
    for index in range(3):
        row = []
        for title, answer in (answers[index], answers[index + 3]):
            row.append(paragraph(f"<b>{title}</b> {answer}", "recall"))
        recall_rows.append(row)
    recall = Table(recall_rows, colWidths=[CONTENT / 2, CONTENT / 2], hAlign="LEFT")
    recall.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (0, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, -1), 12),
        ("LEFTPADDING", (1, 0), (1, -1), 12),
        ("RIGHTPADDING", (1, 0), (1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(recall)
    frame = Frame(LEFT, 38, CONTENT, HEIGHT - 96, leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    estimate = sum(item.wrap(CONTENT, 10000)[1] + item.getSpaceBefore() + item.getSpaceAfter() for item in story)
    frame.addFromList(story, pdf)
    if story:
        raise RuntimeError(f"Page 2 overflow: {len(story)} remaining elements; estimate {estimate:.1f}")
    pdf.showPage()
    return estimate


def main():
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=landscape(A4), pageCompression=1)
    pdf.setTitle("Metro Route Planner - Architecture and Flow")
    pdf.setAuthor("Metro Route Planner learning project")
    pdf.setSubject("Two-page revision: architecture, Dijkstra, BFS, DFS, worked example and recall")
    first_page(pdf)
    estimate = second_page(pdf)
    pdf.save()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(stream.getvalue())
    print(json.dumps({"path": str(OUTPUT), "authored_pages": 2, "page_2_estimated_height": estimate}, indent=2))


if __name__ == "__main__":
    main()
