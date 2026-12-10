# The balance sheet balances at the wrong scale

BK Technologies’ March 31, 2024 balance sheet says its figures are in thousands. The assets tag omits the scale, and SEC Frames returned **$50,579** when checked on December 10, 2026. The filing shows **$50,579,000**. The liabilities and liabilities-plus-equity tags carry the same error. All three still have just one observation for that exact period in the checked Company Facts response, so comparing same-period observations cannot surface them. [Original assets row](https://www.sec.gov/Archives/edgar/data/2186/000165495424005809/bkti_10q.htm#fid_448) · [Frozen API observations](bk-current-quarter-frames.json)

| March 31, 2024 | Original inline XBRL, USD | Displayed balance sheet, USD | SEC Frames, checked Dec 10 |
| --- | ---: | ---: | ---: |
| Assets | 50,579 | 50,579,000 | 50,579 |
| Liabilities | 29,062 | 29,062,000 | 29,062 |
| Stockholders’ equity | 21,517 | 21,517,000 | 21,517,000 |
| Liabilities and stockholders’ equity | 50,579 | 50,579,000 | 50,579 |

The original tags satisfy 29,062 + 21,517 = 50,579. The statement also balances after all three terms are multiplied by 1,000. The checked Frames response for equity has the right amount from a later filing. The December 2023 comparative column in the same 10-Q has four analogous errors, included in the paired review below. Both columns together are evidence from one filing incident.

[XBRL US’s balance-sheet scaling rule](https://xbrl.us/data-rule/dqc_0192/) looks for filings from accelerated or large accelerated filers in which every balance-sheet amount is at most $1m. BK’s cover identifies it as a non-accelerated filer. This replay uses the declared units of the specific table and checks individual data points. It does not run the DQC validator.

## Comparison against original filings

Reviewed all 21 cases the unchanged-terms rule settled in the [191-pair cohort](results.jsonl), all four cases with unchanged terms but neither candidate reconciling, and the four BK comparative balance-sheet rows where the unchanged-terms rule abstained. The [29-row review](statement-scale-review.csv) links both filings and gives the basis for each label. Flyte’s tag refers to the total of a fair-value-hierarchy table, for which the review withheld a magnitude. DarioHealth’s three labels score scale only. Its EPS note uses positive loss magnitudes, and the consolidated statement identifies the amounts as losses.

| Pair method | Correct | Wrong | Abstained | Coverage among 28 adjudicated pairs |
| --- | ---: | ---: | ---: | ---: |
| Unchanged-term arithmetic | 21 | 0 | 7 | 21/28 |
| Neighboring-period heuristic | 17 | 11 | 0 | 28/28 |

All nine disagreements on the 21 arithmetic calls went to arithmetic after filing review. The four newly checked rows are three Runway Growth net-assets periods and Bain Capital Specialty Finance’s 2022 net assets. Across the full 191 flagged pairs the unchanged-terms rule made 21 calls. The 28 adjudicated rows were selected for this comparison and cannot estimate precision across the full corpus.

The filing-local check reads an explicit scale in the table or its nearest text sibling. It matches the filing’s entity, exact fact period, USD measure, and inline amount, then multiplies the visible digits by the written unit. It issues a warning only when the two magnitudes differ by exactly 1,000. Conflicting headings or ambiguous facts withhold a result. In Tigo’s Q1 2024 geographic note, the preceding prose says millions, the table heading says thousands, and the primary income statement independently confirms $9.802m. The prototype abstains on that occurrence.

On the 28 adjudicated pairs, the filing-local check found **18 of the 28 incorrect-scale observations**, with **zero warnings on the 28 correct-scale observations**. Nine alerts use only the earlier filing, **159–365 days before the specific comparative filings in this cohort**. This measures the date gap to the cited comparatives. It does not establish that no intervening public disclosure had the correct value. The separate BK current-quarter check recovered the printed magnitude for all four original tags from the May 2024 filing alone.

## Replay

From the repository root, with your contact details in the SEC user agent:

```sh
SEC_USER_AGENT='Your Name you@example.com' \
  uv run --no-project --with lxml python scale-reconciliation/replay-statement-scale.py \
  --cache /tmp/statement-scale-sec --out /tmp/statement-scale-replay.json
```

[Recorded replay](statement-scale-replay.json) includes the dates, filing hashes, matching fact IDs where present, heading text and review outcome. The prototype reports display magnitudes for review. Sign and presentation scope calls still require source evidence. Review time and performance on an unseen cohort have yet to be measured.

Made by SLIME
