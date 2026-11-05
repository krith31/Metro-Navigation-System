"""Check the guide's text coverage and body bounds after visual rendering."""
from pathlib import Path
import json
import re

import pdfplumber


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "output/pdf/metro_route_planner_intuition.md"
PDF = ROOT / "output/pdf/metro_route_planner_intuition.pdf"


def normalized(text):
    return "".join(character.lower() for character in text if character.isalnum())


def main():
    sections = SOURCE.read_text(encoding="utf-8").split("<!-- PAGE -->")
    errors = []
    report = []
    with pdfplumber.open(PDF) as document:
        if len(document.pages) != 8:
            errors.append(f"Expected eight pages, got {len(document.pages)}")
        for index, (page, section) in enumerate(zip(document.pages, sections), 1):
            text = page.extract_text(layout=False) or ""
            clean = normalized(text)
            # Reading a whole table line can interleave text from adjacent cells.
            # Also inspect each column independently to check complete cell text.
            table_width = page.width - 35 * 72 / 25.4
            if index == 3:
                widths = [83, table_width - 217, 134]
            elif index == 5:
                widths = [83, table_width - 176, 93]
            elif index == 6:
                widths = [table_width - 116, 116]
            else:
                widths = []
            column_text = []
            column_left = 17.5 * 72 / 25.4
            for width in widths:
                column_text.append(normalized(page.crop((column_left, 0, column_left + width, page.height)).extract_text() or ""))
                column_left += width
            for line in section.splitlines():
                line = line.strip()
                if not line or line.startswith("[diagram:"):
                    continue
                if line.startswith("|"):
                    chunks = [cell.strip() for cell in line.strip("|").split("|")]
                    chunks = [cell for cell in chunks if not re.fullmatch(r":?-+:?", cell)]
                else:
                    chunks = [line.lstrip("#> ")]
                for column, chunk in enumerate(chunks):
                    in_column = line.startswith("|") and column < len(column_text) and normalized(chunk) in column_text[column]
                    if normalized(chunk) not in clean and not in_column:
                        errors.append(f"Page {index}: missing or reordered text: {chunk[:90]}")
            if "\ufffd" in text or "\u25a0" in text:
                errors.append(f"Page {index}: unexpected replacement or square glyph")
            words = page.extract_words()
            body = [word for word in words if 50 <= word["top"] < 806]
            for word in body:
                if word["x0"] < 48 or word["x1"] > 547 or word["bottom"] > 792:
                    errors.append(f"Page {index}: body bounds violation: {word['text']}")
            footer = f"{index} / 8"
            if footer not in text:
                errors.append(f"Page {index}: missing footer")
            report.append({"page": index, "extracted_words": len(text.split()),
                           "body_bottom": round(max((word["bottom"] for word in body), default=0), 1),
                           "text_coverage": "checked"})
    result = {"pages": report, "errors": errors}
    destination = ROOT / "tmp/pdfs/intuition-text-qa.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
