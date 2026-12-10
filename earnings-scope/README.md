# Does an SEC earnings fact match the shareholder line?

We froze a 16-issuer sample from the December 8, 2026 IJR holdings. Two reviewers checked original statements against the same-accession, exact-quarter Company Facts value. They found 15 matches and one unavailable case on the EDGAR route. The automated rule confirmed two explicit parent rows, abstained on 13 available filings, and raised zero warnings. On the separate known T3 Defense case it warned on the $307,000 difference between consolidated and stockholders’ earnings. This sample measures how often the check can confirm an obvious clean row. It contains no newly found scope mismatch, so it leaves detection coverage on unseen errors unknown. [Manual review with exact source rows](manual-review.csv) · [Automated results](results.csv) · [T3 Defense control](control-results.csv)

## Two source gaps for model refreshes

- **Preferred Bank.** The SEC submissions endpoint supplied no original 10-Q. Preferred Bank files quarterly reports with the FDIC. Its own October 23 release prints $32.948 million net income for the quarter ended September 30, 2026. A worksheet can record that source and reported period separately. The earnings release is outside the frozen EDGAR comparison. [Issuer report on its filing route](https://s1.q4cdn.com/312270857/files/doc_downloads/Regulatory_Filings_Updated/8-K_8-K_06-10-2021_311.pdf#page=55) · [Q3 2026 earnings release](https://preferredbank.q4ir.com/press-releases/news-details/2026/Preferred-Bank-Reports-Third-Quarter-Results/default.aspx)
- **Hub Group.** Its historical September 2025 row matches at $28.554 million. The source manifest gives that period explicitly. An analyst refreshing September 2026 needs a pending filing status. The issuer filed a late-filing notice for the September 2026 quarter. [SEC notice](https://www.sec.gov/Archives/edgar/data/940942/000119312526455499/3q26_12b-25.htm)

An earnings scope check has to know which measure the model requests. Concentra’s primary statement has $65.886 million attributable to the company and a separate $64.498 million available to common stockholders. Ordinary consolidated net income also has its own row. Keep the requested metric in the workbook. [Concentra statement](https://www.sec.gov/Archives/edgar/data/2014596/000201459626000077/cghp-20260930.htm#f-153)

## Replay

The manifest records the original filing hashes and the Company Facts response hashes. The facts directory preserves the two inspected concepts for the selected accession and period. The script uses the frozen facts, original filing, exact period, printed label, same-table context, units and the visible signed noncontrolling-interest line for its warning. It reports review evidence and leaves the model values untouched.

```sh
cd earnings-scope
SEC_USER_AGENT='Your Name you@example.com' python fetch_filings.py /tmp/sec-earnings-scope
uv run --no-project --with lxml python replay.py manifest.json /tmp/sec-earnings-scope /tmp/scope.csv
cmp results.csv /tmp/scope.csv
uv run --no-project --with lxml python replay.py control-manifest.json /tmp/sec-earnings-scope /tmp/scope-control.csv
cmp control-results.csv /tmp/scope-control.csv
```

[Protocol](protocol.md) · [Roster](roster.json)

Made by SLIME
