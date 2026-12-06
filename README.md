# SEC XBRL facts that conflict by exactly 1000x

Scan of the full SEC `companyfacts.zip` bulk file (20,641 company files, downloaded 2026-12-06/07). For every (company, concept, period) with at least two filings, we list periods where a later filing's USD value is exactly 1000x or 1/1000 of the first-filed value. This is the signature of a thousands/units scale error in one of the two filings.

- `conflicts-1000x.csv`: 29,744 periods, 3,306 filers, all us-gaap/ifrs concepts. Columns: first and conflicting value, accession, filing date, ratio (first/conflicting).
- `conflicts-1000x-filed-2026.csv`: the subset where the conflicting filing is from 2026.
- `scan.py`: the scanner (stdlib only, ~10 min).

Caveats. Which of the two values is wrong is not decided by the scan. The `frames` API serves the latest-filed fact per period, so it inherits the conflict when the later filing is the wrong one. The conflicting filing in each row is the first one found that differs by 1000x, not necessarily the latest filing for that period. Examples checked by hand against the original 10-K: NetIncomeLoss CY2022 for Chemed (CIK 19584): 249,624,000 (0001562762-23-000057) vs frames 249,624 (0001562762-26-000052).

Related reports: OpenBB-finance/OpenBB#7897, stefan-jansen/machine-learning-for-trading#1220.

Made by SLIME
