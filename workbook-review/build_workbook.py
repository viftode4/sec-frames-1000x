"""Package an existing filing export as a filterable Excel workbook."""
import argparse
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from map_cells import FACT_KEY, fact_key, read_figure_links, read_rows

FIELDS = (
    "ticker", "cik", "form", "filed", "accession", "concept", "start", "end",
    "unit", "value", "multiple_values", "filing_url", "api_url",
)
WIDTHS = (12, 12, 12, 14, 24, 58, 14, 14, 14, 22, 21, 20, 20)


def add_table(sheet, rows, header, widths):
    sheet.append(header)
    for row in rows:
        sheet.append(row)
    for cell in sheet[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = PatternFill("solid", fgColor="183451")
    for index, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.freeze_panes = "B2"
    sheet.auto_filter.ref = sheet.dimensions


def format_observations(sheet):
    for row in sheet.iter_rows(min_row=2):
        for index in (3, 6, 7):
            if row[index].value:
                row[index].number_format = "yyyy-mm-dd"
        row[9].number_format = "#,##0.########"
        for index, label in ((11, "Filing index"), (12, "Company Facts")):
            row[index].hyperlink = row[index].value
            row[index].value = label
            row[index].style = "Hyperlink"
        if len(row) > len(FIELDS) and row[-1].value:
            row[-1].hyperlink = row[-1].value
            row[-1].value = "Reported figure"
            row[-1].style = "Hyperlink"


def observation_key(row):
    return (*fact_key(row), Decimal(row["value"]))


SCALE_FIELDS = ("status", "display_magnitude_usd", "heading", "statement_url")
SCALE_ORDER = ("scale_conflict", "ambiguous_heading", "ambiguous_fact", "other_difference",
               "source_unavailable", "missing_heading", "agrees")


def add_scale_review(book, input_path, observation_keys):
    seen = set()
    rows = []
    for row in read_rows(input_path, (*FACT_KEY, "value", *SCALE_FIELDS)):
        amount = Decimal(row["value"])
        key = (*fact_key(row), amount)
        if key in seen or key not in observation_keys or row["unit"] != "USD":
            raise ValueError(f"{input_path}: duplicate or unknown USD observation {key}")
        if row["status"] not in SCALE_ORDER:
            raise ValueError(f"{input_path}: unknown scale review status {row['status']}")
        proposed = Decimal(row["display_magnitude_usd"]) if row["display_magnitude_usd"] else None
        url = urlsplit(row["statement_url"])
        if url.scheme != "https" or url.netloc != "www.sec.gov" or not url.path.startswith("/Archives/"):
            raise ValueError(f"{input_path}: invalid SEC statement link for {key}")
        if proposed is not None and (not proposed.is_finite() or proposed < 0):
            raise ValueError(f"{input_path}: invalid display magnitude for {key}")
        if row["status"] == "agrees" and proposed != abs(amount):
            raise ValueError(f"{input_path}: agreement does not match the tagged amount for {key}")
        if row["status"] == "scale_conflict" and (
            proposed is None or proposed == abs(amount)
            or abs(amount) not in (proposed * 1000, proposed / 1000)
        ):
            raise ValueError(f"{input_path}: warning does not differ by 1,000× for {key}")
        seen.add(key)
        rows.append((row["status"], *key[:5], amount, proposed, row["heading"], row["statement_url"]))

    sheet = book.create_sheet("Scale review")
    add_table(sheet, sorted(rows, key=lambda row: (SCALE_ORDER.index(row[0]), *row[1:6])),
              ("Status", "CIK", "Accession", "Concept", "Period start", "Period end",
               "Tagged USD", "Display magnitude USD", "Printed unit", "Statement"),
              (23, 12, 24, 55, 15, 15, 22, 24, 60, 25))
    for row in sheet.iter_rows(min_row=2):
        row[-2].data_type = "s"
        for cell in row[6:8]:
            cell.number_format = "#,##0.########"
        if row[-1].value:
            row[-1].hyperlink = row[-1].value
            row[-1].value = "Open original filing"
            row[-1].style = "Hyperlink"


def add_target_period_review(book, requests, evidence):
    from target_period import EVIDENCE_FIELDS, period_key, resolve

    sheet = book.create_sheet("Target refresh", 1)
    add_table(sheet, resolve(requests, evidence),
              ("Ticker", "Requested metric", "Period start", "Period end", "Unit",
               "Review status", "Verified value", "Source type", "Source", "Locator"),
              (12, 49, 14, 14, 12, 34, 20, 25, 20, 68))
    for row in sheet.iter_rows(min_row=2):
        for index in (2, 3):
            row[index].number_format = "yyyy-mm-dd"
        row[6].number_format = "#,##0.########"
        if row[8].value:
            row[8].hyperlink = row[8].value
            row[8].value = "Open source"
            row[8].style = "Hyperlink"
        for index in (0, 1, 4, 9):
            row[index].data_type = "s"
        row[9].alignment = Alignment(wrap_text=True, vertical="center")
        sheet.row_dimensions[row[0].row].height = 36

    sources = book.create_sheet("Target sources", 2)
    add_table(sources,
              ((*period_key(row), row["source_kind"], Decimal(row["value"]) if row["value"] else None,
                row["url"], row["locator"]) for row in read_rows(evidence, EVIDENCE_FIELDS)),
              ("Ticker", "Source metric", "Period start", "Period end", "Unit",
               "Source type", "Reported or derived value", "Source", "Locator"),
              (12, 49, 14, 14, 12, 26, 22, 20, 68))
    for row in sources.iter_rows(min_row=2):
        for index in (2, 3):
            row[index].number_format = "yyyy-mm-dd"
        row[6].number_format = "#,##0.########"
        row[7].hyperlink = row[7].value
        row[7].value = "Open source"
        row[7].style = "Hyperlink"
        for index in (0, 1, 4, 8):
            row[index].data_type = "s"
        row[8].alignment = Alignment(wrap_text=True, vertical="center")
        sources.row_dimensions[row[0].row].height = 36


def build(input_csv, output, figure_links=None, scale_review=None, target_period=None):
    with input_csv.open(newline="") as stream:
        source_rows = list(csv.DictReader(stream))

    links = {}
    if figure_links is not None:
        links = read_figure_links(figure_links, (observation_key(row) for row in source_rows))

    groups = defaultdict(list)
    for item in source_rows:
        key = tuple(item[field] for field in ("cik", "accession", "concept", "end", "unit"))
        groups[key].append(item)
    ambiguous = {
        key for key, group in groups.items()
        if len({item["start"] for item in group}) > 1
        and len({Decimal(item["value"]) for item in group}) > 1
    }

    def values(item):
        row = dict(item)
        for field in ("filed", "start", "end"):
            row[field] = date.fromisoformat(row[field]) if row[field] else None
        row["value"] = Decimal(row["value"])
        row["multiple_values"] = bool(int(row["multiple_values"]))
        result = [row[field] for field in FIELDS]
        if links:
            result.append(links.get(observation_key(item)))
        return result

    book = Workbook()
    guide = book.active
    guide.title = "Start here"
    guide.column_dimensions["A"].width = 28
    guide.column_dimensions["B"].width = 95
    for label, detail in (
        ("Filing spreadsheet refresh", "IfToDo IT • public filing sample"),
        ("Coverage", f"{len(source_rows):,} observations from {len({item['accession'] for item in source_rows})} SEC filings."),
        ("Observations", "Filter by ticker, accession, concept, period start, period end and unit. Use the filing and Company Facts links to check the source."),
        ("Period review", f"{len(ambiguous)} groups have the same filing, metric, unit and end date with different starts and values. Sort or filter to compare the reported periods."),
        ("Multiple values", "TRUE flags competing values for the same key in the export."),
        ("Dates", "The filed date identifies the source filing. Start and end identify the fact's period. An empty start indicates a point-in-time fact."),
        ("Scope", "This public sample covers standardized entity-level tags in the source export."),
    ):
        guide.append((label, detail))
    if links:
        guide.append(("Reported figure", f"{len(links)} checked links open at the figure in the original filing. Other rows link to the filing index and Company Facts."))
    if scale_review is not None:
        guide.append(("Scale review", "Check display magnitudes against the linked statement before approving a change. The Observations tab retains the tagged values."))
    if target_period is not None:
        guide.append(("Target refresh", "Open the target-period review to see verified amounts, notices and unresolved cells."))
    for row in guide.iter_rows():
        row[0].font = Font(bold=True, color="183451")
        row[1].alignment = Alignment(wrap_text=True, vertical="center")
        guide.row_dimensions[row[0].row].height = 30

    header = [field.replace("_", " ").capitalize() for field in FIELDS]
    header[11:] = ["Filing source", "API source"]
    widths = WIDTHS
    if links:
        header.append("Reported figure")
        widths = (*WIDTHS, 20)
    observations = book.create_sheet("Observations")
    add_table(observations, (values(item) for item in source_rows), header, widths)
    format_observations(observations)
    review = book.create_sheet("Period review")
    add_table(
        review,
        (values(item) for key in sorted(ambiguous) for item in groups[key]),
        header,
        widths,
    )
    format_observations(review)
    if scale_review is not None:
        add_scale_review(book, scale_review, {observation_key(row) for row in source_rows})
    if target_period is not None:
        add_target_period_review(book, *target_period)
    book.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--figure-links", type=Path)
    parser.add_argument("--scale-review", type=Path)
    parser.add_argument("--target-period", type=Path, nargs=2, metavar=("REQUESTS", "REVIEWED_EVIDENCE"))
    args = parser.parse_args()
    build(args.observations, args.output, args.figure_links, args.scale_review, args.target_period)
