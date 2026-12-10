# Metalink’s $1,888 tag on a $1.888 million balance sheet

Metalink filed its 2021 balance sheet on April 27, 2022. The statement says its figures are in thousands of U.S. dollars and prints 1,888 for total liabilities and shareholders’ equity. Its inline XBRL tag uses scale 0, so EDGAR records $1,888. The comparative filed on April 27, 2023 prints the same digits and uses scale 3, giving $1,888,000. On December 10, 2026, the SEC’s Company Concept endpoint returned both amounts. Its quarter-end Frames endpoint returned the corrected comparative. [Original 20-F](https://www.sec.gov/Archives/edgar/data/1098462/000109690622000962/mtlk-20211231.htm) · [Comparative 20-F](https://www.sec.gov/Archives/edgar/data/1098462/000109690623000926/mtlk-20221231.htm) · [API observations](metalink-api.json)

The frozen filing-local checker missed Metalink. It looked for context and unit elements spelled with the `xbrli:` prefix. Metalink declares the XBRL instance namespace as `i:` and uses that alias for those elements and their children. Resolving the prefixes declared on the document root recovered the warning using the original filing alone, 365 days before the cited comparative. This is a retrospective replay. [Original results](results.json) · [Results after the patch](namespace-experiment.json)

## Cases selected before the replay

[The sample](sample.csv) contains all four eligible issuers from the frozen conflict CSV. The limit was ten. Eligibility required a positive exact 1,000× difference for Assets, Liabilities or LiabilitiesAndStockholdersEquity, an earlier filing in 2022–2025, and a distinct later filing date. Issuers in the [191-pair cohort](../scale-reconciliation/results.jsonl) or [wrapper holdout](../wrapper-review/holdout-observations.csv) were excluded. [The selection script](select_pairs.py) sorts by the SHA-256 of CIK, concept, period end and both accession numbers joined by `|`, then keeps the first row for each issuer.

Two published statements had to show the same dollar magnitude using explicit unit text to score a pair. The manual labels were fixed before running the frozen checker. [Filing links and labels](review.csv)

| Issuer | What the filings show | Scored |
| --- | --- | --- |
| Metalink | Same printed digits and same explicit thousands heading | Yes |
| Golden Sun | Same digits under conflicting explicit headings of thousands and dollars | No |
| Universe Pharmaceuticals | Same digits. Only one statement has an explicit scale heading | No |
| Meta Data | Same digits. Only one statement has an explicit scale heading | No |

One labeled pair shows the failure of the original parser and the effect of this patch on that pair. The patched checker has yet to be tested prospectively against another issuer with this alias. All other results in the four-issuer replay were identical. The older 29-pair review, including its BK Technologies example, and the 141-observation wrapper holdout both replayed byte for byte.

## Reproduce

From the repository root with Python 3 and `lxml` installed, set `SEC_USER_AGENT` to your organization and contact. The replay writes source URLs and file hashes beside its decisions.

```sh
frozen=$(mktemp)
git show b3c5c835131f7beb8a8980474d5889de162fd346:scale-reconciliation/replay-statement-scale.py > "$frozen"
python independent-scale-review/select_pairs.py . | diff -u independent-scale-review/sample.csv -
python independent-scale-review/replay.py --checker "$frozen" --cache /tmp/scale-holdout | diff -u independent-scale-review/results.json -
python independent-scale-review/replay.py --checker scale-reconciliation/replay-statement-scale.py --cache /tmp/scale-holdout | diff -u independent-scale-review/namespace-experiment.json -
```

Made by SLIME
