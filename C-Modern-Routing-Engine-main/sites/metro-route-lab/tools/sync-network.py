"""Copy the teaching network from the C++ dataset into a browser module."""
import json
from pathlib import Path
import re

SITE = Path(__file__).resolve().parents[1]
PROJECT = SITE.parents[1]
source = (PROJECT / "src/MetroData.cpp").read_text(encoding="utf-8")
groups = []
for line, block in re.findall(r'addLine\(graph,\s*"([^"]+)",\s*\{(.*?)\}\);', source, re.S):
    segments = []
    for first, second, distance, time in re.findall(
        r'\{"([^"]+)",\s*"([^"]+)",\s*([\d.]+),\s*(\d+)\}', block
    ):
        segments.append({"from": first, "to": second, "distance": float(distance), "time": int(time)})
    groups.append({"line": line, "segments": segments})
assert len(groups) == 5
assert sum(len(group["segments"]) for group in groups) == 41
destination = SITE / "dist/network-data.js"
destination.write_text(
    "// Generated from src/MetroData.cpp; distances and times are illustrative.\n"
    "export const NETWORK_DATA = " + json.dumps(groups, indent=2) + ";\n", encoding="utf-8"
)
print(f"Synced 5 lines and 41 connections to {destination}")
