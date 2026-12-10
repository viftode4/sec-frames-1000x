# September 2026 target-period refresh

[Download the Excel workbook](refresh.xlsx)

The request list covers six earnings cells for July 1 through September 30, 2026. A cell fills only when reviewed evidence matches the company, requested metric, start and end dates, and unit. The source tab keeps each amount and its locator, including historical or competing values.

| Ticker | Requested metric | Result |
|---|---|---|
| APLE | Consolidated net income | $60,473,000 |
| CON | Net income attributable to the parent | $65,886,000 |
| DFNS | Net income attributable to company stockholders | $11,429,000 |
| HUBG | Net income attributable to the parent | Pending filing |
| PFBC | Consolidated net income | $32,948,000 |
| EXSR | Consolidated net income | Source conflict, $8,868,000 vs $8,869,000 |

The same exact-period rule filled three cells using only the reviewed SEC evidence and four using the mixed sources. Hub Group’s September 2025 10-Q stays historical. Its November 2026 late-filing notice identifies the requested quarter. [Hub Group notice](https://www.sec.gov/Archives/edgar/data/940942/000119312526455499/3q26_12b-25.htm)

For Preferred Bank, the issuer’s October 23 release and FDIC BankFind’s `NETINCQ` agree. Exchange Bank’s quarterly statement prints $8.868 million, while BankFind returns $8.869 million. BankFind’s June-to-September change in its year-to-date series is also $8.869 million. These sources use amounts published in thousands. The cause of the $1,000 difference remains unresolved. [Preferred Bank release](https://preferredbank.q4ir.com/press-releases/news-details/2026/Preferred-Bank-Reports-Third-Quarter-Results/default.aspx) · [Exchange Bank quarterly statement](https://www.exchangebank.com/uploads/financial-reports/Statement-of-Condition-Q3-2026-PRESS-ver-1.pdf#page=2) · [FDIC explanation of quarterly income fields](https://banks.data.fdic.gov/bankfind-suite/help?helpTopic=disclaimers-and-methodologies)

This is a small, deliberately mixed sample using reviewed metrics and sources. The workbook intake gates the values supplied to it. Source discovery and grading were done separately. The raw SEC tab preserves the reported tag and date, including T3 Defense’s separately scoped amount. [Reviewed evidence](reviewed-evidence.csv) · [Requested cells](requests.csv) · [Frozen FDIC response](fdic-financials.json)

From the repository root:

```sh
uv run --no-project --with openpyxl==3.1.5 python workbook-review/build_workbook.py \
  target-refresh/reported-sec-facts.csv /tmp/refresh.xlsx \
  --target-period target-refresh/requests.csv target-refresh/reviewed-evidence.csv
```

Use `target-refresh/sec-only-evidence.csv` in the same command to reproduce the SEC-only baseline.

Made by SLIME
