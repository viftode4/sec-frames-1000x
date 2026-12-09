"""Screen filing pairs for 1,000x conflicts settled by unchanged accounting terms."""

import argparse
import csv
import hashlib
import json
import os
import time
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen


EQUATIONS = (
    {"Assets": 1, "LiabilitiesAndStockholdersEquity": -1},
    {"Assets": 1, "Liabilities": -1,
     "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest": -1},
    {"Assets": 1, "Liabilities": -1, "StockholdersEquity": -1},
    {"AssetsNet": 1, "Assets": -1, "Liabilities": 1},
    {"AssetsNet": 1, "StockholdersEquity": -1},
    {"GrossProfit": 1, "RevenueFromContractWithCustomerExcludingAssessedTax": -1,
     "CostOfRevenue": 1},
    {"IncomeLossFromContinuingOperations": 1,
     "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest": -1,
     "IncomeTaxExpenseBenefit": 1},
    # Candidate check: valid for consolidated income without discontinued operations.
    # Require it to hold exactly for the other accession, and review the statements
    # before treating a result as an error.
    {"ProfitLoss": 1,
     "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest": -1,
     "IncomeTaxExpenseBenefit": 1},
)
TAGS = {tag for equation in EQUATIONS for tag in equation}
FORMS = {"10-K", "10-Q"}


def facts_index(company):
    index = defaultdict(set)
    concepts = company["facts"].get("us-gaap", {})
    for tag in TAGS:
        for fact in concepts.get(tag, {}).get("units", {}).get("USD", []):
            index[tag, fact["accn"], fact.get("start", ""), fact["end"]].add(fact["val"])
    return index


def evaluate(row, index):
    tag = row["concept"].split(":")[1]
    filings = row["first_accn"], row["latest_accn"]
    period = row["start"], row["end"]
    left, right = (Decimal(row[name]) for name in ("first_val", "latest_val"))
    if left != right * 1000 and right != left * 1000:
        return "unexpected_ratio", []
    if any(index.get((tag, filing, *period)) != {value}
           for filing, value in zip(filings, (left, right))):
        return "target_missing_or_ambiguous", []

    comparisons = []
    for equation in (equation for equation in EQUATIONS if tag in equation):
        terms = {}
        for peer, coefficient in equation.items():
            if peer == tag:
                continue
            first, second = (index.get((peer, filing, *period), set()) for filing in filings)
            if first != second or len(first) != 1:
                break
            terms[peer] = (coefficient, next(iter(first)))
        else:
            implied = -sum(coefficient * value for coefficient, value in terms.values()) / Decimal(equation[tag])
            comparisons.append({
                "target_coefficient": equation[tag],
                "terms": terms,
                "implied_usd": str(implied),
                "supports": "first" if implied == left else "second" if implied == right else None,
            })
    choices = {result["supports"] for result in comparisons if result["supports"]}
    if len(choices) == 1:
        return choices.pop(), comparisons
    if len(choices) > 1:
        return "equations_disagree", comparisons
    return ("neither_reconciles" if comparisons else "no_unchanged_terms"), comparisons


def load_company(cik, cache, user_agent):
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json"
    path = cache / f"CIK{int(cik):010d}.json"
    if not path.exists():
        if not user_agent:
            raise OSError("Uncached input. Set SEC_USER_AGENT to your name and contact.")
        time.sleep(0.25)
        with urlopen(Request(url, headers={"User-Agent": user_agent}), timeout=20) as response:
            payload = response.read()
        json.loads(payload)
        path.write_bytes(payload)
    payload = path.read_bytes()
    return facts_index(json.loads(payload, parse_float=Decimal)), url, hashlib.sha256(payload).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("judged_csv", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--since", default="2023-01-01")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    with args.judged_csv.open(newline="") as stream:
        for row in csv.DictReader(stream):
            if (row["concept"] in {f"us-gaap:{tag}" for tag in TAGS}
                    and row["latest_filed"] >= args.since
                    and row["first_form"] in FORMS and row["latest_form"] in FORMS):
                groups[row["cik"]].append(row)

    tally = Counter()
    with args.out.open("w") as out:
        for cik, rows in groups.items():
            try:
                index, url, sha = load_company(cik, args.cache, os.getenv("SEC_USER_AGENT"))
            except (OSError, ValueError) as error:
                print(f"{cik}: {error}", flush=True)
                tally["fetch_failure"] += len(rows)
                continue
            for row in rows:
                status, evidence = evaluate(row, index)
                tally[status] += 1
                result = dict(row, status=status, evidence=evidence, companyfacts=url, sha256=sha)
                print(json.dumps(result, default=str), file=out)
    print(json.dumps(dict(sorted(tally.items())), indent=2))
    if tally["fetch_failure"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
