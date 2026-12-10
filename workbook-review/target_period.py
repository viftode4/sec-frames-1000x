"""Resolve a workbook's requested periods against reviewed filing evidence."""
from collections import defaultdict
from datetime import date
from decimal import Decimal
from urllib.parse import urlsplit

from map_cells import read_rows

KEY = ("ticker", "metric", "start", "end", "unit")
EVIDENCE_FIELDS = (*KEY, "source_kind", "value", "url", "locator")
SOURCE_ORDER = ("SEC filing", "FDIC BankFind", "Issuer disclosure")
SOURCE_KINDS = (*SOURCE_ORDER, "SEC late-filing notice")


def period_key(row):
    start = date.fromisoformat(row["start"]) if row["start"] else None
    end = date.fromisoformat(row["end"])
    if (start and start > end) or any(not row[key] for key in ("ticker", "metric", "unit")):
        raise ValueError(f"Invalid target or source period: {row}")
    return row["ticker"], row["metric"], start, end, row["unit"]


def resolve(requests_path, evidence_path):
    evidence = defaultdict(list)
    history = defaultdict(list)
    for row in read_rows(evidence_path, EVIDENCE_FIELDS):
        key = period_key(row)
        kind = row["source_kind"]
        amount = Decimal(row["value"]) if row["value"] else None
        url = urlsplit(row["url"])
        if (kind not in SOURCE_KINDS or url.scheme != "https" or not url.hostname
                or url.username or not row["locator"]
                or (kind == "SEC late-filing notice") != (amount is None)
                or (amount is not None and not amount.is_finite())):
            raise ValueError(f"Invalid reviewed evidence: {row}")
        evidence[key].append((kind, amount, row["url"], row["locator"]))
        if amount is not None:
            history[(key[0], key[1], key[4])].append((key[3], row["url"]))

    seen = set()
    for row in read_rows(requests_path, KEY):
        key = period_key(row)
        if key in seen:
            raise ValueError(f"Duplicate requested cell: {key}")
        seen.add(key)
        candidates = evidence[key]
        figures = [item for item in candidates if item[1] is not None]
        if len({item[1] for item in figures}) > 1:
            yield (*key, "Review conflicting amounts", None, "", "", "See both amounts in Target sources.")
            continue
        if figures:
            kind, amount, url, locator = min(figures, key=lambda item: SOURCE_ORDER.index(item[0]))
            yield (*key, "Verified for target period", amount, kind, url, locator)
            continue
        historical = [item for item in history[(key[0], key[1], key[4])] if item[0] < key[3]]
        if candidates:
            kind, _, url, locator = candidates[0]
            if historical:
                locator += f" Latest reviewed historical period ended {max(historical)[0]}."
            yield (*key, "Filing pending for target period", None, kind, url, locator)
        elif historical:
            end, url = max(historical)
            yield (*key, "Historical period only", None, "Historical source", url, f"Period ended {end}.")
        else:
            yield (*key, "No verified target-period value", None, "", "", "")
