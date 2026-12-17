"""Cross-check the reviewed answer polarities and numbers against the official workbook and table."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from refresh import SCORING, require


class Concordance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = {}
        self.cells = []
        self.value = None
        self.new = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.cells = []
            self.new = False
        elif tag == "sup":
            self.new = True
        elif tag == "td":
            self.value = ""

    def handle_data(self, text):
        if self.value is not None:
            self.value += text

    def handle_endtag(self, tag):
        if tag == "td" and self.value is not None:
            text = self.value.strip()
            self.cells.append("" if text == "Not applicable" else text)
            self.value = None
        if tag == "tr" and len(self.cells) == 5:
            q = "Q" + self.cells[0].zfill(2)
            if q in SCORING:
                require(q not in self.rows, f"Duplicate question number {q}")
                self.rows[q] = {"new": self.new, "numbers": self.cells[3::-1]}


def workbook(path):
    """Read only the documented sheets for this fixed PSES release."""
    with ZipFile(path) as book:
        shared = ["".join(t.itertext()) for t in ET.fromstring(book.read("xl/sharedStrings.xml"))]

        def sheet(number):
            rows = {}
            xml = ET.fromstring(book.read(f"xl/worksheets/sheet{number}.xml"))
            for r in xml.findall(".//{*}row"):
                row = {}
                for cell in r.findall("{*}c"):
                    column = re.sub(r"\d+$", "", cell.attrib["r"])
                    val = cell.findtext("{*}v")
                    if val is not None:
                        row[column] = shared[int(val)] if cell.get("t") == "s" else val
                if row.get("A") in SCORING:
                    require(row["A"] not in rows, f"Repeated definition {row['A']}")
                    rows[row["A"]] = row
            return rows

        options, positions = sheet(6), sheet(10)
        return {q: [options[q][chr(ord("A") + int(i))] for i in positions[q]["D"].split(",")] for q in SCORING}


def check(xlsx, html):
    table = Concordance()
    table.feed(html.read_text(encoding="utf-8"))
    measures = workbook(xlsx)
    for q, definition in SCORING.items():
        require(q in table.rows, f"Missing concordance for {q}")
        require(dict(table.rows[q], measure=measures[q]) == definition, f"Scoring or numbering changed for {q}")
    print(f"Verified {len(measures)} answer definitions and question-number histories")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("concordance", type=Path)
    args = parser.parse_args()
    check(args.workbook, args.concordance)
