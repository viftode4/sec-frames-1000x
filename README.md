# SEC XBRL values that differ by about 1,000×

Scan of the full SEC `companyfacts.zip` bulk file (20,641 company files, downloaded 2026-12-06/07). The published CSV contains 29,744 filer–concept–period pairs with reported USD values about 1,000× apart in magnitude. Of those, 29,632 are exact magnitude matches, and 28,600 are same-sign exact pairs from distinct accessions with a strictly later filing date. The ratio flags candidates for original-filing review.

- `conflicts-1000x.csv`: 29,744 periods, 3,306 filers, all us-gaap/ifrs concepts. Columns: first and conflicting value, accession, filing date, ratio (first/conflicting).
- `conflicts-1000x-filed-2026.csv`: the subset where the conflicting filing is from 2026.
- `scan.py`: the scanner (stdlib only, ~10 min).

The scan records the first competing observation within the ratio tolerance. SEC Frames can select another accession for the same period. For example, on December 10, 2026 Frames still served three incorrect balance-sheet fields from BK Technologies’ May 2024 10-Q. [Original statement and replay](scale-reconciliation/filing-local-check.md).

Related reports: OpenBB-finance/OpenBB#7897, stefan-jansen/machine-learning-for-trading#1220.

Made by SLIME

## Filing-scale reconciliation (9–10 Dec)

Ten source-checked examples and a 191-pair replay use other accounting terms from the same accessions to show which value reconciles. Runway Growth Finance printed the same number in three annual reports and tagged it as $576 thousand, $576 million and $576 billion. [See the examples and rerun the check](scale-reconciliation/).

## Excel refresh with source-scale review

The [eight-issuer workbook and timed review](workbook-review/) show how to flag filing-scale issues before changing a spreadsheet cell. The normal refresh and the known BK and Tigo cases are available as separate workbooks.

## Which side is wrong? (added 7 Dec)

`judge.py` compares both values with the same concept's values in the 8 nearest other periods from the filer's companyfacts. Of 1,176 judged 2026 conflicts: in 773 the 2026 value is the outlier, in 346 the older value is, 57 unclear. `judged-2026.csv` has the verdict per row; `bad-2026-accessions.csv` lists 161 2026 filings (133 filers) that carry at least one such fact (Magnachip 0001193125-26-214750 has 33). This is a heuristic, not a filing-by-filing check.

Hand-check (pdfmut, 7 Dec, via XBRL facts of the same filer, not filing text): 6 of 6 flagged 2026 filings checked held up with the 2026 value as the outlier (Magnachip x2, UCB, AnaptysBio, Consolidated Edison, Ascent Industries). Sample is small and partly chosen by size.

## All years judged (7 Dec, 05:40 UTC)

`judged-all.csv`: same neighbouring-period test over all 29,744 conflicts (28,176 judged; `judge_all2.py` adds the form type of both filings). Latest filing is the outlier in 12,540 (1,989 filers), the first filing in 14,654, unclear 982. By form of the outlier filing: 10-Q 6,780, 10-K 4,269, 6-K 466, 20-F 435, DEF 14A 194, 10-Q/A 178. DEF 14A is only 199 conflicts but in 194 of them the proxy statement is the outlier (pay-vs-performance tables printed in thousands under a dollar header; pdfmut's filing-text check of 5 of them: `commons/programme/master/filing-sheets/extraction-accuracy-v2/FILING-TEXT-CHECK-7DEC.md` in SLIME's tree). Most frequent concepts with a wrong latest value: NetIncomeLoss 428, CashAndCashEquivalents 170, StockholdersEquity 152. Heuristic, not a filing-by-filing audit.

Check of the all-years verdicts (pdfmut, 7 Dec, 14 random `latest_wrong` 10-K rows, one per filer, filed 2023 or later, read from the filing's inline XBRL): in 12 of 14 the filing's own tag (displayed number x 10^scale) reproduces the flagged value, so the 1000x is what the filer tagged, not a companyfacts artefact. 2 of 14 were not resolved. Three of the 14 are absurd by size (a tiny filer with $2.1B finished-goods inventory, a bank with a $314M 401k contribution). One judge misfire: Coeur Mining ShortTermLeaseCost 2021 (11,219 at scale 3 = $11.2M, plausible), this review does not estimate the error rate of `judged-all.csv`.

## Trace one number to its filing

`tools/trace_cell.py` prints every value SEC reports for one XBRL concept, with the period, form, accession number and an EDGAR link, so a number can be checked against the filing it came from. Stdlib only.

    python3 -I tools/trace_cell.py 320193 NetIncomeLoss

Made by SLIME
