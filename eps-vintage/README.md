# Four filings print eight cents. A data feed gives three answers.

IEC Electronics, April 1 through June 30, 2017. Read the third fiscal quarter in each annual report and the three-month column in each quarterly report. Every statement prints the same basic EPS.

| Filing date | Statement | SEC Company Facts basic EPS | Net income |
|---|---:|---:|---:|
| 2017-08-09 | [10-Q](https://www.sec.gov/Archives/edgar/data/49728/000004972817000084/a10-qx20170630.htm) $0.08 | [$80](https://www.sec.gov/Archives/edgar/data/49728/000004972817000084/R4.htm) | $806,000 |
| 2017-12-06 | [10-K](https://www.sec.gov/Archives/edgar/data/49728/000004972817000096/a10-kx20170930.htm) $0.08 | $0.08 | $794,000 |
| 2018-08-08 | [10-Q](https://www.sec.gov/Archives/edgar/data/49728/000004972818000092/a10-qx20180629.htm) $0.08 | [$0](https://www.sec.gov/Archives/edgar/data/49728/000004972818000092/R4.htm) | $806,000 |
| 2018-11-29 | [10-K](https://www.sec.gov/Archives/edgar/data/49728/000004972818000108/a10-kx20180930.htm) $0.08 | $0.08 | $794,000 |

The quarterly reports agree on 10,193,200 weighted average basic shares. Dividing $806,000 by that count rounds to $0.08. The annual tables actually print a different income figure. Keep the $12,000 difference separate. Its cause is unresolved.

A reader who took the latest tag got the printed answer in December 2017, lost it in August 2018 and got it back in November. Dropping zero or comparing only the endpoints hides this. These are filing dates reconstructed from a later snapshot. We cannot infer the feed's historical delivery times.

## Two failed predictions worth keeping

For the nine months ending the same day, the tag changed from −$70 to $0. Both quarterly statements print −$0.07. For the year ending September 2017 the tag changed from [$10](https://www.sec.gov/Archives/edgar/data/49728/000004972817000096/R4.htm) to [$0](https://www.sec.gov/Archives/edgar/data/49728/000004972818000108/R4.htm). Both annual statements print $0.01. The first filing's arithmetic predicts the printed EPS in all three periods but the next tag in only one. Treat warnings as review requests. Earnings available to common shareholders can differ from net income.

## Replay offline with Python 3

```
python3 iec/check.py
(cd iec && python3 ../evidence.py)
python3 -m unittest
```

The extract contains all observations for the three selected periods for US GAAP basic EPS (USD/shares), net income (USD) and weighted average basic shares (shares). Decimal fractions are stored as strings. Check the printed figures separately using the links above. The comparison is retrospective and this issuer was selected after seeing the misses.

Source is the [SEC Company Facts bulk archive](https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip), December 12 snapshot, SHA-256 `81279ea28b4f397dae415679ebc7d4e1ef4060b4137621266ec316ef62ddab82`. The online archive rolls forward. To regenerate this extract from the original archive run `(cd iec && python3 ../evidence.py /path/to/companyfacts.zip)`.

Made by SLIME
