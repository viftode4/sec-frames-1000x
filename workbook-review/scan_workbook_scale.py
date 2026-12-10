"""Generate filing-scale review rows for a frozen workbook export."""

import argparse
import csv
import hashlib
import json
import os
import time
from collections import Counter
from decimal import Decimal
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from lxml import html

from map_cells import FACT_KEY, read_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--checker", type=Path, required=True, help="published replay-statement-scale.py")
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    spec = spec_from_file_location("statement_scale", args.checker)
    checker = module_from_spec(spec)
    spec.loader.exec_module(checker)
    agent = os.environ.get("SEC_USER_AGENT")
    filings = {}

    def fetch(url, path):
        if not path.exists():
            if not agent:
                parser.error("Set SEC_USER_AGENT to your organisation and contact for uncached SEC inputs.")
            time.sleep(0.25)
            with urlopen(Request(url, headers={"User-Agent": agent}), timeout=30) as response:
                payload = response.read()
            path.write_bytes(payload)
        return path.read_bytes()

    @lru_cache(maxsize=3)
    def load_filing(cik, accession):
        sec_base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}"
        try:
            submissions = f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json"
            catalog = json.loads(fetch(submissions, args.cache / f"{cik}.json"))["filings"]["recent"]
            document = catalog["primaryDocument"][catalog["accessionNumber"].index(accession)]
            url = f"{sec_base}/{document}"
            payload = fetch(url, args.cache / f"{accession}.html")
            filings[accession] = {"url": url, "sha256": hashlib.sha256(payload).hexdigest()}
            return html.fromstring(payload), url
        except (URLError, TimeoutError, ValueError, KeyError) as error:
            filings[accession] = {"error": str(error)}
            return None, f"{sec_base}/{accession}-index.htm"

    counts = Counter()
    fields = (*FACT_KEY, "value", "status", "display_magnitude_usd", "heading", "statement_url")
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in read_rows(args.observations, (*FACT_KEY, "value")):
            if row["unit"] != "USD":
                counts["other_unit"] += 1
                continue
            tree, url = load_filing(row["cik"], row["accession"])
            status, magnitude, locators = "source_unavailable", None, []
            if tree is not None:
                period = tuple(row[key] for key in ("start", "end") if row[key])
                status, magnitude, locators = checker.local_check(
                    tree, row["cik"], f"us-gaap:{row['concept']}", period, Decimal(row["value"])
                )
            counts[status] += 1
            ids = {x["id"] for x in locators if x["id"]}
            if len(ids) == 1:
                url += f"#{ids.pop()}"
            heading = sorted({text for item in locators for text in item["heading"]})
            writer.writerow(dict(row, status=status, display_magnitude_usd=magnitude,
                                 heading=" | ".join(heading), statement_url=url))
    manifest = {
        "observations_sha256": hashlib.sha256(args.observations.read_bytes()).hexdigest(),
        "checker_sha256": hashlib.sha256(args.checker.read_bytes()).hexdigest(),
        "filings": filings, "counts": counts,
    }
    args.manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps(counts, sort_keys=True))
    if counts["source_unavailable"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
