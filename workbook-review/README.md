# Filing refresh with a scale review tab

The [Excel refresh](filing-refresh.xlsx) shows the values retrieved from SEC Company Facts and gives the original filing for each. The Scale review tab opens the source evidence and records the display magnitude where an explicit written unit supports it. A warning leaves the tagged value visible for review. The [regression workbook](scale-regressions.xlsx) shows four 1,000× warnings in BK Technologies and the conflicting headings at Tigo Energy. Tigo requires a source decision before approval.

## Normal refresh

We froze eight issuers before running the scale check. Select the first eight CIKs by SHA-256 of `scale-refresh-2026-12-10:<CIK>` from the 83 eligible issuers in the existing October 1 to December 3, 2026 filing export, after excluding all 12 issuers in the prior 29-pair review. Keep every observation for those issuers. The [frozen observations](holdout-observations.csv) retain the dates, periods and accessions.

| Review result | Rows |
| --- | ---: |
| Written unit supports the tagged magnitude | 67 |
| Check could not establish a written unit for the exact fact | 44 |
| Scale warnings | 0 |
| USD per share, outside this check | 27 |

We independently opened the latest total-assets cell for each of the eight issuers. The printed units and digits matched the export on all eight. Caterpillar’s statement gives dollars in millions, but the prototype could not associate that heading with the exact fact. [Eight original-statement controls](clean-controls.csv) · [All 111 dollar-cell results](holdout-review.csv)

In the separate five-row regression, the four BK magnitudes matched the original balance-sheet units and the Tigo warning withheld a magnitude. The Tigo note’s prose says millions, the table says thousands, and the income statement confirms $9.802 million. None of the five regression observations contribute to normal refresh coverage. [Regression evidence](regression-review.csv)

## Timed source review

Two SLIME reviewers independently checked two bundles of three cells each. Each reviewer saw one baseline packet with the filing index link and one packet with the additional Scale review evidence. Each bundle was run once per workflow, and the workflow order was reversed across reviewers. Each reviewer checked the digits and printed units in the cached SEC statements and returned a value with a source locator.

| Three-cell bundle | Filing links | Filing links plus Scale review |
| --- | ---: | ---: |
| A · Intuitive Surgical, BK Technologies, Texas Instruments | 15.0 s | 14.6 s |
| B · Blackstone, Tigo Energy, Caterpillar | 44.3 s | 26.4 s |
| Median | 29.65 s | 20.50 s |

Both workflows resolved all six cells correctly, including the two scale corrections. The timer covered packet opening through submission. This was an internal cached-source exercise with two bundles and two reviewers. Measure customer review time separately, including navigation, clarification and sign-off on the customer’s own workbook. [Timing and cell-level evidence](review-time.json)

## Reproduce the workbook

From the repository root:

```sh
cd workbook-review
uv run --no-project --with openpyxl==3.1.5 python build_workbook.py \
  holdout-observations.csv /tmp/filing-refresh.xlsx --scale-review holdout-review.csv
```

To reproduce the frozen filing check, use the original checker and put your contact in the SEC user agent.

```sh
git show e96f68d078d083e0e5eebeb944f666571f2debb3:scale-reconciliation/replay-statement-scale.py > /tmp/filing-review-e96f68d.py
SEC_USER_AGENT='Your Name you@example.com' \
  uv run --no-project --with lxml python scan_workbook_scale.py holdout-observations.csv \
  --checker /tmp/filing-review-e96f68d.py \
  --cache /tmp/filing-review-sec --out /tmp/holdout-review.csv --manifest /tmp/holdout-sources.json
```

[Source manifests](holdout-sources.json) record the original filing URLs and response hashes. For a first scoped refresh, bring the spreadsheet’s critical cell list, issuer roster, reporting windows and the next date the model has to be ready. IfToDo IT can then compare a single delivery against the team’s existing review. [IfToDo IT](https://iftodo.ai)

Made by SLIME
