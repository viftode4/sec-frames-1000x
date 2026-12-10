"""Replay a filing-local scale warning against a reviewed set of SEC filing pairs."""

import argparse
import csv
import hashlib
import json
import os
import re
import time
from collections import Counter
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from urllib.request import Request, urlopen

from lxml import html


SCALES = {"dollars": 0, "thousands": 3, "millions": 6, "billions": 9}
SCALE_WORDS = re.compile(r"\bin\s+(dollars|thousands|millions|billions)\b", re.I)
US_NUMBER = re.compile(r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?")
NUMBER_FORMATS = {"ixt:numdotdecimal", "ixt:num-dot-decimal"}


def clean(node):
    return " ".join(node.text_content().replace("\u200b", "").split())


def preceding_text(node):
    for sibling in node.itersiblings(preceding=True):
        if not isinstance(sibling.tag, str):
            continue
        if sibling.tag not in {"p", "div", "span"} or sibling.xpath(".//table"):
            break
        paragraph = clean(sibling)
        if paragraph:
            return paragraph
    return ""


def headings(table):
    """Read opening rows and a heading adjacent to the table or its wrapper."""
    nodes = table.xpath("./caption | ./thead/tr | ./tr | ./tbody/tr")[:5]
    candidates = [clean(node) for node in nodes]
    candidates.append(preceding_text(table))
    parent = table.getparent()
    if (parent is not None and parent.tag == "div" and len(parent) == 1
            and not (parent.text or "").strip() and not (table.tail or "").strip()):
        heading = preceding_text(parent)
        if re.fullmatch(r"\(?\s*(?:dollars|u\.s\. dollars|\$)\s+in\s+"
                        r"(?:thousands|millions|billions)\s*\)?", heading, re.I):
            candidates.append(heading)
    return [candidate for candidate in candidates if SCALE_WORDS.search(candidate)]


def local_check(tree, cik, concept, period, tagged_value):
    instance_prefixes = {
        attribute.removeprefix("xmlns:")
        for attribute, uri in tree.attrib.items()
        if attribute.startswith("xmlns:") and uri == "http://www.xbrl.org/2003/instance"
    }

    def instance_tags(*names):
        return {f"{prefix}:{name}" for prefix in instance_prefixes for name in names}

    if not instance_prefixes:
        return "missing_heading", None, []

    contexts = set()
    for context in tree.iter(*instance_tags("context")):
        if any(len(node) for node in context.iterdescendants(*instance_tags("segment", "scenario"))):
            continue
        identifiers = list(context.iterdescendants(*instance_tags("identifier")))
        periods = list(context.iterdescendants(*instance_tags("period")))
        if (len(identifiers) == 1 and clean(identifiers[0]).lstrip("0") == cik.lstrip("0")
                and len(periods) == 1 and tuple(map(clean, periods[0])) == period):
            contexts.add(context.get("id"))

    usd = {
        unit.get("id") for unit in tree.iter(*instance_tags("unit"))
        if len(unit) == 1 and unit[0].tag in instance_tags("measure")
        and clean(unit[0]) == "iso4217:USD"
    }
    evidence = []
    visible_values = set()
    for fact in tree.iter("ix:nonfraction"):
        if (fact.get("name", "").lower() != concept.lower() or fact.get("contextref") not in contexts
                or fact.get("unitref") not in usd or fact.get("format") not in NUMBER_FORMATS):
            continue
        if any(ancestor.tag in {"ix:hidden", "ix:header"} for ancestor in fact.iterancestors()):
            continue
        text = clean(fact)
        if not US_NUMBER.fullmatch(text):
            continue
        literal = Decimal(text.replace(",", ""))
        inline = literal.scaleb(int(fact.get("scale", 0)))
        if fact.get("sign") == "-":
            inline = -inline
        visible_values.add(inline)
        table = next(fact.iterancestors("table"), None)
        if table is None:
            continue
        labels = headings(table)
        scales = {SCALES[word.lower()] for label in labels for word in SCALE_WORDS.findall(label)}
        evidence.append((fact.get("id"), literal, labels, scales))

    locators = [{"id": ident, "heading": labels} for ident, _, labels, _ in evidence if labels]
    if visible_values and visible_values != {tagged_value}:
        return "ambiguous_fact", None, locators
    if any(len(scales) > 1 for _, _, _, scales in evidence):
        return "ambiguous_heading", None, locators
    magnitudes = {
        literal.scaleb(next(iter(scales))) for _, literal, _, scales in evidence if scales
    }
    if len(magnitudes) != 1:
        return ("ambiguous_heading" if magnitudes else "missing_heading"), None, locators
    magnitude = magnitudes.pop()
    if magnitude == abs(tagged_value):
        return "agrees", magnitude, locators
    if magnitude == abs(tagged_value) * 1000 or magnitude * 1000 == abs(tagged_value):
        return "scale_conflict", magnitude, locators
    return "other_difference", magnitude, locators


def pair_key(row):
    return (
        int(row["cik"]), row["concept"], row["start"], row["end"],
        row["first_accn"], row["latest_accn"],
    )


def replay_bk(snapshot, tree):
    results = {}
    for tag, trace in snapshot["concepts"].items():
        original, = [
            fact for fact in trace["companyfacts_observations"]
            if fact["accn"] == snapshot["accession"]
        ]
        frame, = trace["observations"]
        status, magnitude, locators = local_check(
            tree, snapshot["cik"], f"us-gaap:{tag}", (snapshot["period_end"],),
            Decimal(original["val"]),
        )
        results[tag] = {
            "status": status, "original_tagged_usd": original["val"],
            "display_magnitude_usd": magnitude, "locators": locators,
            "observed_frame_usd": frame["val"], "observed_frame_accession": frame["accn"],
            "companyfacts_exact_period_observations": len(trace["companyfacts_observations"]),
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--out", type=Path, help="write per-fact warnings and summary")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    artifact = Path(__file__).resolve().parent
    with (artifact / "statement-scale-review.csv").open(newline="") as stream:
        reviewed = {pair_key(row): row for row in csv.DictReader(stream)}
    with (artifact / "results.jsonl").open() as stream:
        cohort = [json.loads(line) for line in stream]
    arithmetic = {"first": "first", "second": "latest"}
    neighbor = {"first_wrong": "latest", "latest_wrong": "first"}
    methods = {"unchanged_terms": Counter(), "neighbor": Counter(), "filing_local": Counter()}
    lead_days = []
    receipts = []
    covered = set()

    @lru_cache(maxsize=3)
    def document(url, accession):
        path = args.cache / f"{accession}.html"
        if not path.exists():
            agent = os.environ.get("SEC_USER_AGENT")
            if not agent:
                parser.error("Set SEC_USER_AGENT to your name and contact for uncached filings.")
            time.sleep(0.25)
            with urlopen(Request(url, headers={"User-Agent": agent}), timeout=30) as response:
                path.write_bytes(response.read())
        payload = path.read_bytes()
        return html.fromstring(payload), hashlib.sha256(payload).hexdigest()

    for row in cohort:
        key = pair_key(row)
        review = reviewed.get(key)
        if review is None:
            continue
        covered.add(key)
        expected = review["correct_magnitude_usd"]
        if expected:
            for name, call in (("unchanged_terms", arithmetic.get(row["status"])),
                               ("neighbor", neighbor.get(row["verdict"]))):
                outcome = "abstain" if call is None else (
                    "correct" if abs(Decimal(row[f"{call}_val"])) == Decimal(expected) else "wrong"
                )
                methods[name][outcome] += 1
        for side in ("first", "latest"):
            url = review[f"{side}_url"].split("#", 1)[0]
            accession = row[f"{side}_accn"]
            tree, digest = document(url, accession)
            amount = Decimal(row[f"{side}_val"])
            period = tuple(value for value in (row["start"], row["end"]) if value)
            status, magnitude, locators = local_check(tree, row["cik"], row["concept"], period, amount)
            receipt = {
                "key": key, "side": side, "filed": row[f"{side}_filed"], "status": status,
                "original_tagged_usd": amount,
                "display_magnitude_usd": magnitude,
                "expected_magnitude_usd": expected, "source_url": url, "sha256": digest,
                "locators": locators,
            }
            receipts.append(receipt)
            if expected:
                wrong_scale = abs(amount) != Decimal(expected)
                if status == "scale_conflict":
                    result = "correct_warning" if wrong_scale and magnitude == Decimal(expected) else "wrong_warning"
                    methods["filing_local"][result] += 1
                    if side == "first" and result == "correct_warning":
                        methods["filing_local"]["correct_first_filing_warning"] += 1
                        lead_days.append((date.fromisoformat(row["latest_filed"])
                                          - date.fromisoformat(row["first_filed"])).days)
                else:
                    methods["filing_local"]["missed_error" if wrong_scale else "no_warning_on_correct"] += 1
            else:
                methods["filing_local"]["unlabeled_" + status] += 1
    if covered != reviewed.keys():
        raise ValueError(f"{len(reviewed.keys() - covered)} reviewed pairs absent from replay")
    snapshot = json.loads((artifact / "bk-current-quarter-frames.json").read_text())
    bk_tree, bk_digest = document(snapshot["source_url"], snapshot["accession"])
    summary = {
        "cohort": len(cohort), "reviewed": len(covered), "methods": methods,
        "first_filing_days_before_cited_comparative": sorted(lead_days),
    }
    if args.out:
        result = {
            "summary": summary, "filings": receipts,
            "bk_current_quarter": {
                "source_url": snapshot["source_url"], "source_sha256": bk_digest,
                "period_end": snapshot["period_end"], "concepts": replay_bk(snapshot, bk_tree),
            },
        }
        args.out.write_text(json.dumps(result, indent=2, default=str) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
