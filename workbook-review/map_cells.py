"""Resolve analyst-approved workbook cells against a frozen filing export."""

import argparse
import csv
import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


FACT_KEY = ("cik", "accession", "concept", "start", "end", "unit")
MAP_FIELDS = ("sheet", "cell", *FACT_KEY)
EVIDENCE_FIELDS = ("ticker", "form", "filed", "value", "filing_url", "api_url")
VALUE_INDEX = EVIDENCE_FIELDS.index("value")


def read_rows(path, required_fields):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        missing = set(required_fields) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
        for line, row in enumerate(reader, 2):
            if None in row or any(row[field] is None for field in required_fields):
                raise ValueError(f"{path}:{line}: wrong number of columns")
            yield {
                field: row[field] if field == "sheet" else row[field].strip()
                for field in required_fields
            }


def fact_key(row):
    return (str(int(row["cik"])), *(row[field] for field in FACT_KEY[1:]))


def read_figure_links(path, observation_keys):
    known = set(observation_keys)
    links = {}
    for row in read_rows(path, (*FACT_KEY, "value", "figure_url")):
        try:
            key = (*fact_key(row), Decimal(row["value"]))
        except InvalidOperation as error:
            raise ValueError(f"{path}: invalid figure value {row['value']!r}") from error
        if key not in known or key in links:
            raise ValueError(f"{path}: unknown or duplicate observation {key}")
        if not row["figure_url"]:
            raise ValueError(f"{path}: empty figure URL for {key}")
        links[key] = row["figure_url"]
    return links


def map_cells(observations, cell_map, output, figure_links=None):
    facts = defaultdict(set)
    for row in read_rows(observations, (*FACT_KEY, *EVIDENCE_FIELDS)):
        facts[fact_key(row)].add(tuple(row[field] for field in EVIDENCE_FIELDS))
    links = {}
    if figure_links is not None:
        observation_keys = (
            (*key, Decimal(evidence[VALUE_INDEX]))
            for key, matches in facts.items()
            for evidence in matches
        )
        links = read_figure_links(figure_links, observation_keys)

    output_rows = []
    seen = set()
    counts = Counter()
    for row in read_rows(cell_map, MAP_FIELDS):
        sheet, cell = row["sheet"], row["cell"].upper()
        if not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,6}", cell):
            raise ValueError(f"{sheet}!{cell}: enter a single A1 cell address")
        address = (sheet.casefold(), cell)
        if address in seen:
            raise ValueError(f"duplicate target {sheet}!{cell}")
        seen.add(address)
        if any(not row[field] for field in MAP_FIELDS if field != "start"):
            raise ValueError(f"{sheet}!{cell}: enter all fields except start for an instant")
        end = date.fromisoformat(row["end"])
        if row["start"] and date.fromisoformat(row["start"]) > end:
            raise ValueError(f"{sheet}!{cell}: start is after end")
        key = fact_key(row)
        matches = facts.get(key, set())
        status = {0: "missing", 1: "matched"}.get(len(matches), "conflict")
        evidence = next(iter(matches)) if status == "matched" else ("",) * len(EVIDENCE_FIELDS)
        result = (sheet, cell, *key, status, len(matches), *evidence)
        if figure_links is not None:
            figure_url = ""
            if status == "matched":
                figure_url = links.get((*key, Decimal(evidence[VALUE_INDEX])), "")
            result += (figure_url,)
        output_rows.append(result)
        counts[status] += 1

    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        header = (*MAP_FIELDS, "status", "candidate_count", *EVIDENCE_FIELDS)
        if figure_links is not None:
            header += ("figure_url",)
        writer.writerow(header)
        writer.writerows(output_rows)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("cell_map", type=Path)
    parser.add_argument("review_csv", type=Path)
    parser.add_argument("--figure-links", type=Path)
    args = parser.parse_args()
    inputs = (args.observations, args.cell_map, args.figure_links)
    if any(path is not None and args.review_csv.resolve() == path.resolve() for path in inputs):
        parser.error("review output must be separate from all inputs")
    try:
        counts = map_cells(args.observations, args.cell_map, args.review_csv, args.figure_links)
    except ValueError as error:
        parser.error(str(error))
    print(" ".join(f"{status}={counts[status]}" for status in ("matched", "missing", "conflict")))


if __name__ == "__main__":
    main()
