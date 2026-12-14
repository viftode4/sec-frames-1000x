"""Reproduce the four observations in SEC Company Facts, including zero."""
import json
from decimal import Decimal as D
from pathlib import Path

cik, name, series = json.loads(Path(__file__).with_name('evidence.jsonl').read_text())
if cik != 49728:
    raise ValueError(name)
quarter = ('2017-04-01','2017-06-30')
def values(rows):
    result = {}
    for r in rows:
        if (r['start'], r['end']) != quarter:
            continue
        key = (r['filed'],r['accn'],r['form'])
        if key in result:
            raise ValueError(key)
        result[key] = D(r['val'])
    return result
eps, income, shares = map(values, series)
actual = []
for k in sorted(eps):
    row = (eps[k],income[k],shares.get(k))
    print(*k,*row)
    actual.append(row)
if actual != [(80,806000,10193200),(D('.08'),794000,None),
              (0,806000,10193200),(D('.08'),794000,None)]:
    raise ValueError(actual)
