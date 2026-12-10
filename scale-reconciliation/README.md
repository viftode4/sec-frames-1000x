# Which SEC tag is off by 1,000×?

[December 10 follow-up](filing-local-check.md) reviews all 21 arithmetic calls in the original documents and tests a check that uses a single filing. Live SEC Frames still serves three wrong-scale balance-sheet fields from the same BK Technologies filing.

Runway Growth Finance printed the same 2022 net-assets figure, **576,052**, in three annual reports. The inline XBRL encodes it three ways.

| Annual report | Inline scale | Tagged USD |
| --- | ---: | ---: |
| [FY2022](https://www.sec.gov/Archives/edgar/data/1653384/000095017023005814/rway-20221231.htm#F_24a16c57-e35b-41af-9004-1c47e805dc18) | 0 (omitted) | $576,052 |
| [FY2023](https://www.sec.gov/Archives/edgar/data/1653384/000095017024027913/rway-20231231.htm#F_33390d7a-6671-4a9d-aef1-31ccfdd1c942) | 3 | $576,052,000 |
| [FY2025](https://www.sec.gov/Archives/edgar/data/1653384/000119312526104117/rway-20251231.htm#F_fe74f53d-8478-48e1-b267-d85e8ad0b4b9) | 6 | $576,052,000,000 |

The original balance sheet shows assets of $1,141,766,000 and liabilities of $565,714,000. Their difference is $576,052,000. Equity for December 31, 2022 also carries that amount in each filing. [Original balance-sheet equity row](https://www.sec.gov/Archives/edgar/data/1653384/000095017023005814/rway-20221231.htm#F_60860a81-2262-43ac-b290-41b6f46fc085)

[Download ten source-checked rows](source-checked.csv). The other nine cover Tigo Energy and Trans-Lux. Tigo's filings print $9.802m in Q1 2024 net revenue, for example. The 2024 inline tag encodes $9.802bn, while the 2025 comparative encodes $9.802m. In both filings, the matching quarter's $7.036m cost of revenue plus $2.766m gross profit gives $9.802m. The earlier tags overstate five Tigo figures and understate four Trans-Lux figures. The CSV gives the reporting period, both source links, tagged amounts and arithmetic for each example. For the Trans-Lux documents, look for the matching amount in the total row of the revenue note. [Tigo original](https://www.sec.gov/Archives/edgar/data/1855447/000095017024059479/tygo-20240331.htm#F_1a80d5d7-e52c-4776-9c1f-f640f5c5445a) · [Tigo comparative](https://www.sec.gov/Archives/edgar/data/1855447/000095017025064433/tygo-20250331.htm#F_6c820302-cf17-4b6e-b376-dacbb71ab652)

## Cohort test

We ran the check on all 191 rows from the existing judged table whose second filing was dated 2023 or later, whose two filings were 10-Ks or 10-Qs, and whose US GAAP concept appears in a supported equation. This is a cohort of flagged pairs, selected for coverage of those equations. Each companion term had to have the same single USD value in both accessions for the exact period. An equation supported a candidate only if it reconciled exactly.

| Result | Rows |
| --- | ---: |
| First filing reconciles | 6 |
| Second filing reconciles | 15 |
| Neither value reconciles with the available terms | 4 |
| No equation has unchanged, unambiguous companion terms | 154 |
| The pair is not an exact same-sign 1,000× match | 12 |

Nine of the 21 supported pairs disagree with the previous neighboring-period verdict. Five are the Tigo cases verified in the first review. The December 10 review verified the remaining four and the 12 arithmetic calls that agreed with the previous verdict. Accounting identities can fail across presentation scopes, and several tags can share the same scale mistake. Estimating precision or recall beyond these selected rows requires a separately labeled sample.

## Replay

From the repository root, with Python 3.9 or later and your contact in the SEC user agent:

```sh
SEC_USER_AGENT='Your Name you@example.com' python3 scale-reconciliation/reconcile.py \
  judged-all.csv /tmp/scale-companyfacts \
  --out /tmp/scale-results.jsonl
```

[Recorded output](results.jsonl) includes each candidate's source accession, Company Facts URL, input hash and any equation used. The recorded run used the upstream CSV from commit `eb59ea08592af007fdb3b7c849a944186dd320af` and live Company Facts fetched December 9, 2026. A later live fetch can have a different hash. The ten-row filing check can be repeated independently from the SEC documents in the CSV.

Made by SLIME
