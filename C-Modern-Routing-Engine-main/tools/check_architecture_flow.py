"""Verify the revision PDF and independently validate its small routing example."""
from collections import deque
from pathlib import Path
import heapq
import json

import pdfplumber


ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "output/pdf/Metro_Route_Planner_Architecture_and_Flow.pdf"


def verify_example():
    graph = {name: [] for name in "ABCDE"}
    for first, second, cost in (("A", "B", 2), ("B", "C", 3), ("C", "D", 1.5), ("D", "E", 4), ("A", "E", 15)):
        graph[first].append((second, cost))
        graph[second].append((first, cost))
    all_paths = []

    def enumerate_paths(path, cost):
        if path[-1] == "E":
            all_paths.append((cost, tuple(path)))
            return
        for neighbor, weight in graph[path[-1]]:
            if neighbor not in path:
                enumerate_paths(path + [neighbor], cost + weight)

    enumerate_paths(["A"], 0)
    assert min(cost for cost, _ in all_paths) == 10.5
    assert min(len(path) - 1 for _, path in all_paths) == 1
    assert all_paths == [(10.5, tuple("ABCDE")), (15, ("A", "E"))]

    distances = {name: float("inf") for name in graph}
    distances["A"] = 0
    work = [(0, "A")]
    trace = []
    while work:
        cost, station = heapq.heappop(work)
        if cost > distances[station]:
            continue
        trace.append((station, cost))
        if station == "E":
            break
        for neighbor, weight in graph[station]:
            if cost + weight < distances[neighbor]:
                distances[neighbor] = cost + weight
                heapq.heappush(work, (cost + weight, neighbor))
        if station == "A":
            assert sorted(work) == [(2, "B"), (15, "E")]
        if station == "B":
            assert sorted(work) == [(5, "C"), (15, "E")]
        if station == "D":
            assert sorted(work) == [(10.5, "E"), (15, "E")]
    assert trace == [("A", 0), ("B", 2), ("C", 5), ("D", 6.5), ("E", 10.5)]

    queue = deque(["A"])
    discovered = {"A"}
    expanded = []
    while queue:
        station = queue.popleft()
        expanded.append(station)
        if station == "E":
            break
        for neighbor, _ in graph[station]:
            if neighbor not in discovered:
                discovered.add(neighbor)
                queue.append(neighbor)
        if station == "A":
            assert list(queue) == ["B", "E"]
        if station == "B":
            assert list(queue) == ["E", "C"]
    assert expanded == ["A", "B", "E"]
    return {"minimum_km": 10.5, "minimum_hops": 1, "dijkstra_removal_order": trace,
            "bfs_removal_order": expanded, "dfs_first_path": list(all_paths[0][1])}


def main():
    details = {"worked_example": verify_example(), "pages": []}
    with pdfplumber.open(DOCUMENT) as pdf:
        assert len(pdf.pages) == 2, "Document must contain exactly two pages."
        for number, page in enumerate(pdf.pages, 1):
            assert page.width > page.height, "Both pages must be landscape."
            text = page.extract_text() or ""
            assert f"{number} / 2" in text
            assert "\ufffd" not in text and "\u25a0" not in text
            words = page.extract_words()
            assert all(24 <= word["x0"] and word["x1"] < page.width - 19 for word in words), "Horizontal clipping."
            assert all(8 <= word["top"] and word["bottom"] < page.height - 7 for word in words), "Vertical clipping."
            if number == 1:
                for phrase in ("Dijkstra", "BFS", "DFS", "Stale proposal?", "Untried neighbor?", "Mental Model", "RouteResult"):
                    assert phrase in text, f"Missing flowchart label: {phrase}"
            else:
                for phrase in ("Stage Explanations", "What Happens", "Why It Matters", "Mini Dry Run", "Why This Approach Works", "Interview Quick Recall"):
                    assert phrase in text, f"Missing required section: {phrase}"
                for phrase in ("1 Main idea?", "2 Why this approach?", "3 What is maintained?", "4 Most important decision?", "5 Time and space?", "6 One edge case or limit?"):
                    assert phrase in text, f"Missing recall answer: {phrase}"
            details["pages"].append({"page": number, "words": len(text.split()),
                                      "minimum_font_size": min(round(character["size"], 1) for character in page.chars),
                                      "bounds_checked": True})
    print(json.dumps(details, indent=2))


if __name__ == "__main__":
    main()
