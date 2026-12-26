"""Trace one XBRL number back to every filing that reported it.

Usage: python3 -I trace_cell.py CIK CONCEPT [--taxonomy us-gaap]
Example: python3 -I trace_cell.py 320193 NetIncomeLoss
(Find a CIK on https://www.sec.gov/edgar/searchedgar/companysearch.)

Prints each reported value for CIK and CONCEPT with its period, unit,
form, accession number, filing date and a link to the filing index on SEC
EDGAR, so a number in a model can be checked against the exact filing it
came from. Stdlib only. Needs internet access to sec.gov.
"""
import json
import sys
import urllib.error
import urllib.request

UA = "SLIME-trace-cell/0.1 research tool (contact via iftodo.ai)"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def company_name(cik):
    try:
        return get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").get("name", "")
    except Exception:
        return ""


def main(argv):
    taxonomy = "us-gaap"
    args = []
    i = 0
    while i < len(argv):
        if argv[i] == "--taxonomy":
            taxonomy = argv[i + 1]
            i += 2
        else:
            args.append(argv[i])
            i += 1
    if len(args) != 2:
        raise SystemExit(__doc__)
    cik, concept = int(args[0]), args[1]
    title = company_name(cik)
    url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/{taxonomy}/{concept}.json"
    try:
        data = get(url)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"SEC returned HTTP {e.code} for CIK {cik} and {taxonomy}:{concept}. Check the CIK and the concept name.")
    print(f"{title} (CIK {cik:010d}) {taxonomy}:{concept} - {data.get('label', '')}")
    rows = []
    for unit, facts in data.get("units", {}).items():
        for f in facts:
            rows.append((f.get("end", ""), f.get("filed", ""), unit, f))
    if not rows:
        raise SystemExit("no reported values for this concept")
    rows.sort(key=lambda r: (r[0], r[1]))
    for end, filed, unit, f in rows:
        accn = f.get("accn", "")
        folder = accn.replace("-", "")
        link = f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{accn}-index.htm"
        print(
            f"period_end={end} value={f.get('val')} unit={unit} "
            f"form={f.get('form', '')} fy={f.get('fy', '')} fp={f.get('fp', '')} "
            f"filed={filed} accession={accn} {link}"
        )


if __name__ == "__main__":
    main(sys.argv[1:])
