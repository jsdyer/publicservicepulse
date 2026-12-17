"""Reproduce the reviewed Treasury Board PSES edition, using only the standard library."""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SOURCE = "https://open.canada.ca/data/en/dataset/7f625e97-9d02-4c12-a756-1ddebb50e69f"
CSV_URL = "https://www.canada.ca/content/dam/tbs-sct/documents/datasets/ses-2025/subset-1-sous-ensemble-1.csv"
YEARS = ["2019", "2020", "2022", "2024"]
COUNTS = [5100, 6016, 7132, 10383]
HEADERS = set("""LEVEL1ID LEVEL2ID LEVEL3ID LEVEL4ID LEVEL5ID SURVEYR BYCOND DESCRIP_E DESCRIP_F
DEMCODE QUESTION TITLE_E TITLE_F ANSWER1 ANSWER2 ANSWER3 ANSWER4 ANSWER5 ANSWER6 ANSWER7
POSITIVE NEUTRAL NEGATIVE AGREE SCORE5 SCORE100 ANSCOUNT DEPT_E DEPT_F INDICATORID INDICATORENG
INDICATORFRA SUBINDICATORID SUBINDICATORENG SUBINDICATORFRA""".split())
# Fingerprint every logical row, including unused questions. Row and field order are immaterial.
SOURCE_HASH = "cd8927b05766f9cb505c10d3e6a2e0294f7aa27217eeb1ffc55ed381bd53e574"
SNAPSHOT_HASH = "e10b14cb7bed4f83ded6f3361745c57fa0e26c61f496fd1777bbb13b0568220f"
SCORING = json.loads((ROOT / "scripts/scoring.json").read_text(encoding="utf-8"))


def encode(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_cell(row):
    value, count = row["POSITIVE"], row["ANSCOUNT"]
    if value in ("X", "", "9999"):
        return {"X": "X", "": "blank", "9999": "unscored"}[value]
    require(value.isdecimal() and 0 <= int(value) <= 100, "Unexpected positive percentage")
    require(count.isdecimal() and int(count) >= 10 and int(count) % 5 == 0, "Invalid published answer count")
    return [int(value), int(count)]


def extract(stream):
    reader = csv.DictReader(stream, strict=True)
    require(set(reader.fieldnames or []) == HEADERS and len(reader.fieldnames) == len(HEADERS), "CSV schema changed")
    hashes = []
    seen = set()
    departments, questions, series = {}, {}, {}
    excluded = collections.Counter()
    for row in reader:
        require(None not in row and None not in row.values(), f"Broken record near line {reader.line_num}")
        require(not row["BYCOND"] and not row["DEMCODE"] and
                all(row[k] == "0" for k in ("LEVEL3ID", "LEVEL4ID", "LEVEL5ID")), "Unexpected breakdown")
        hashes.append(hashlib.sha256(encode(row)).digest())
        dept = row["LEVEL1ID"] + "-" + row["LEVEL2ID"]
        q, year = row["QUESTION"], row["SURVEYR"]
        require(re.fullmatch(r"\d{2}-\d{1,3}", dept) and year in YEARS, "Invalid department or year")
        key = dept, q, year
        require(key not in seen, f"Duplicate result {key}")
        seen.add(key)
        name = row["DEPT_E"].strip()
        require(name and departments.setdefault(dept, name) == name, f"Department name drift for {dept}")
        cell = read_cell(row)
        if q not in SCORING:
            require(isinstance(cell, str), f"Unreviewed scored question {q}")
            excluded[cell] += 1
            continue
        index = YEARS.index(year)
        spec = SCORING[q]
        require(spec["numbers"][index] and (year == "2024" or not spec["new"]), f"No concordance for {key}")
        title = row["TITLE_E"].strip()
        prefix = "Question " + spec["numbers"][-1] + ". "
        require(title.startswith(prefix), f"Question label mismatch at {key}")
        info = dict(spec, text=title[len(prefix):], topic=row["SUBINDICATORENG"].strip())
        require(questions.setdefault(q, info) == info, f"Question changed at {key}")
        series.setdefault(dept, {}).setdefault(q, [None] * len(YEARS))[index] = cell
    require(len(seen) == 67910, f"Expected 67,910 records, found {len(seen)}")
    fingerprint = hashlib.sha256(b"".join(sorted(hashes))).hexdigest()
    require(fingerprint == SOURCE_HASH, f"Release changed, review logical SHA-256 {fingerprint}")
    return dict(years=YEARS, edition="2024", captured="2026-12-17", source=SOURCE,
                inputRows=len(seen), excluded=excluded, series=series, questions=questions, departments=departments)


def validate(data):
    require(data["years"] == YEARS and set(data["questions"]) == set(SCORING), "Survey coverage changed")
    require(len(data["departments"]) == 94 and set(data["departments"]) == set(data["series"]), "Missing organizations")
    counts = [0] * len(YEARS)
    omissions = collections.Counter()
    for org in data["series"].values():
        require(set(org) == set(SCORING), "Incomplete question coverage")
        for cells in org.values():
            require(len(cells) == len(YEARS), "Mismatched wave count")
            for i, cell in enumerate(cells):
                if isinstance(cell, list):
                    pct, n = cell
                    require(type(pct) is int and 0 <= pct <= 100 and type(n) is int and n >= 10 and n % 5 == 0, "Bad cell")
                    counts[i] += 1
                elif cell is not None:
                    omissions[cell] += 1
    require(counts == COUNTS and omissions == {"blank": 387, "X": 145, "unscored": 6000}, "Result totals drifted")
    require(sum(counts) + sum(omissions.values()) + sum(data["excluded"].values()) == data["inputRows"] == 67910, "Rows lost")
    require(data["series"]["00-0"]["Q01"] == [None, [83, 188350], [84, 189360], [79, 186345]], "Check historical join")
    digest = hashlib.sha256(encode(data)).hexdigest()
    require(digest == SNAPSHOT_HASH, f"Review derived SHA-256 {digest}")


def verify_bundle(web):
    config = json.loads((web / "config.json").read_text("utf-8"))
    require(re.fullmatch(r"survey-\d{4}\.json", config["snapshot"]), "Unsafe edition filename")
    data = json.loads((web / config["snapshot"]).read_text("utf-8"))
    validate(data)
    require(type(config["pageSize"]) is int and 0 < config["pageSize"] <= len(data["questions"]), "Bad page size")
    require(all(k in data["departments"].values() and re.fullmatch("[a-z0-9-]+", v)
                for k, v in config["expenses"].items()), "Invalid organization cross-link")
    require({config["department"], config["comparison"]} <= data["departments"].keys() and
            config["department"] != config["comparison"], "Invalid department pair")
    require(set(config["topics"]) | {config["question"]} <= data["questions"].keys(), "Invalid question preset")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Use a local copy of the complete labelled Subset 1 CSV")
    parser.add_argument("--check", action="store_true", help="Validate committed data without network access")
    args = parser.parse_args()
    if args.check:
        verify_bundle(WEB)
    else:
        source = args.csv.open("rb") if args.csv else urllib.request.urlopen(CSV_URL, timeout=90)
        with source, io.TextIOWrapper(source, encoding="cp1252", newline="") as stream:
            data = extract(stream)
        validate(data)
        target = WEB / ("survey-" + data["edition"] + ".json")
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            candidate = Path(tmp) / target.name
            candidate.write_bytes(encode(data))
            candidate.replace(target)
    print(f"Verified {sum(COUNTS):,} published percentages across {len(SCORING)} questions")


if __name__ == "__main__":
    main()
