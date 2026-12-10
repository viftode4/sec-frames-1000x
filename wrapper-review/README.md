# Unit headings outside a financial statement table

Caterpillar places “(Dollars in millions)” immediately before a plain wrapper containing its balance sheet. The original scan abstained on four cells. Allowing one such wrapper recovers assets and liabilities plus equity for the two dates. The September 30, 2026 assets row prints 106,843 million dollars. [Caterpillar balance sheet](https://www.sec.gov/Archives/edgar/data/18230/000001823026000057/cat-20260930.htm#f-188)

A wrapper must be a div containing only the table and whitespace. Its nearest eligible text sibling must consist solely of an explicit dollar-unit heading. Conflicting headings still yield an abstention.

| Sample | USD facts | Unit-supported agreements, before → after | Warnings, before → after |
|---|---:|---:|---:|
| Original workbook, where this layout was discovered | 111 | 67 → 71 | 0 → 0 |
| New eight-issuer holdout | 113 | 61 → 61 | 0 → 0 |
| BK Technologies and Tigo regression | 5 | 0 → 0 | 4 → 4 |

The new sample has 141 observations from WELL, SHOP, AMD, MA, V, LOW, CB and PGR, including 28 observations in other units. The two checkers produced byte-identical USD review CSVs on this sample. The four gains come from one known issuer, so the holdout gives no evidence that the extra layout increases coverage elsewhere. The 52 USD abstentions in the holdout still need separate coverage work.

Run from the repository root with your name and contact in `SEC_USER_AGENT`.

```sh
old_checker=$(mktemp --suffix=.py)
git show e96f68d078d083e0e5eebeb944f666571f2debb3:scale-reconciliation/replay-statement-scale.py > "$old_checker"
for version in original wrapper; do
  checker=scale-reconciliation/replay-statement-scale.py
  if [ "$version" = original ]; then checker="$old_checker"; fi
  uv run --no-project --with lxml python workbook-review/scan_workbook_scale.py \
    wrapper-review/holdout-observations.csv --checker "$checker" \
    --cache /tmp/filing-review-sec --out "/tmp/$version-review.csv" \
    --manifest "/tmp/$version-sources.json"
done
cmp /tmp/original-review.csv /tmp/wrapper-review.csv
cmp wrapper-review/holdout-review.csv /tmp/wrapper-review.csv
```

[Four recovered rows](caterpillar-recovered.csv) · [Holdout sources and hashes](holdout-sources.json) · [Frozen Excel pilot and original checker](https://github.com/viftode4/sec-frames-1000x/tree/e96f68d078d083e0e5eebeb944f666571f2debb3/workbook-review)

Made by SLIME
