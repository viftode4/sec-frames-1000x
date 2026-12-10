"""Reproduce the pre-registered sample from the frozen SEC conflict corpus."""
import csv
import hashlib
import json
import sys
from pathlib import Path


def select(root):
    with (root / "scale-reconciliation/results.jsonl").open() as stream:
        excluded = {str(json.loads(line)["cik"]) for line in stream}
    with (root / "wrapper-review/holdout-observations.csv").open(newline="") as stream:
        excluded.update(str(int(row["cik"])) for row in csv.DictReader(stream))

    concepts = {"Assets", "Liabilities", "LiabilitiesAndStockholdersEquity"}
    hash_fields = ("cik", "concept", "end", "first_accn", "latest_accn")
    candidates = []
    with (root / "conflicts-1000x.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if (row["cik"] in excluded or row["start"]
                    or row["concept"] not in {f"us-gaap:{tag}" for tag in concepts}
                    or not "2022" <= row["first_filed"][:4] <= "2025"
                    or row["first_filed"] >= row["latest_filed"]
                    or row["first_accn"] == row["latest_accn"]):
                continue
            small, large = sorted(int(row[key]) for key in ("first_val", "latest_val"))
            if small > 0 and large == 1000 * small:
                digest = hashlib.sha256("|".join(row[key] for key in hash_fields).encode()).hexdigest()
                candidates.append((digest, row))

    selection = []
    for _, row in sorted(candidates, key=lambda candidate: candidate[0]):
        if row["cik"] in excluded:
            continue
        excluded.add(row["cik"])
        selection.append(row)
        if len(selection) == 10:
            return selection
    return selection


if __name__ == "__main__":
    pairs = select(Path(sys.argv[1]))
    writer = csv.DictWriter(sys.stdout, fieldnames=pairs[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(pairs)
