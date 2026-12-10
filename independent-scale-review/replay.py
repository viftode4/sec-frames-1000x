"""Replay the frozen filing-local check on manually reviewed EDGAR documents."""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
import time
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import urldefrag
from urllib.request import Request, urlopen

from lxml import html


def read_rows(file):
    with file.open(newline="") as stream:
        return list(csv.DictReader(stream))


def load_document(url, cache):
    url = urldefrag(url).url
    path = cache / f"{hashlib.sha256(url.encode()).hexdigest()}.html"
    if not path.exists():
        agent = os.environ["SEC_USER_AGENT"]
        time.sleep(0.35)
        with urlopen(Request(url, headers={"User-Agent": agent}), timeout=30) as response:
            path.write_bytes(response.read())
    payload = path.read_bytes()
    return html.fromstring(payload), hashlib.sha256(payload).hexdigest()


def replay(checker, data, cache):
    labels = {row["cik"]: row for row in read_rows(data / "review.csv")}
    receipts = []
    for pair in read_rows(data / "sample.csv"):
        review = labels[pair["cik"]]
        expected = review["expected_magnitude_usd"]
        for side in ("first", "latest"):
            source = review[f"{side}_source"]
            tree, digest = load_document(source, cache)
            amount = Decimal(pair[f"{side}_val"])
            status, magnitude, locators = checker.local_check(
                tree, pair["cik"], pair["concept"], (pair["end"],), amount,
            )
            outcome = "unscored"
            lead_days = None
            if expected:
                correct = Decimal(expected)
                if status == "scale_conflict":
                    outcome = "correct_warning" if amount != correct and magnitude == correct else "wrong_warning"
                    if side == "first" and outcome == "correct_warning":
                        lead_days = (date.fromisoformat(pair["latest_filed"])
                                     - date.fromisoformat(pair["first_filed"])).days
                else:
                    outcome = "missed_error" if amount != correct else "no_warning_on_correct"
            receipts.append({
                "issuer": pair["name"], "concept": pair["concept"], "period_end": pair["end"],
                "filed": pair[f"{side}_filed"], "tagged_usd": amount,
                "reference_usd": expected or None, "source": source, "source_sha256": digest,
                "status": status, "display_magnitude_usd": magnitude, "locators": locators,
                "outcome": outcome, "days_before_cited_comparative": lead_days,
            })
    return receipts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checker", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("statement_scale", args.checker)
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    data = Path(__file__).resolve().parent
    print(json.dumps(replay(checker, data, args.cache), indent=2, default=str))
