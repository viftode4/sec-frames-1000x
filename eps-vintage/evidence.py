"""Pack or replay the complete in-scope EPS histories of flagged periods."""
from collections import Counter, defaultdict
from pathlib import Path
import csv, json, sys, zipfile
from replay import TAGS, decoder, scan, D

def pack(path, rows):
    periods = defaultdict(set)
    for r in rows:
        periods[int(r[0])].add(tuple(r[1:3]))
    with zipfile.ZipFile(path) as z, open('evidence.jsonl','w') as f:
        for cik, selected in sorted(periods.items()):
            doc = decoder.decode(z.read(f'CIK{cik:010d}.json').decode())
            arrays = []
            for t,u in TAGS:
                series = doc['facts']['us-gaap'][t]['units'][u]
                arrays.append([r for r in series if (r.get('start'),r['end']) in selected])
            print(json.dumps([cik,doc['entityName'],arrays],default=str),file=f)

def verify(rows):
    got=[]
    for line in Path('evidence.jsonl').read_text().splitlines():
        cik,name,arrays=json.loads(line)
        for series in arrays:
            for r in series:
                r['val']=D(r['val'])
        for row in scan(cik,arrays,Counter()):
            got.append(['' if v is None else str(v) for v in row])
    if sorted(rows)!=sorted(got) or not got:
        raise ValueError('prediction mismatch')
    print(len(got),'flags reproduced', Counter(r[-1] for r in got))
    by_company=defaultdict(Counter)
    for r in got:
        by_company[r[0]][r[-1]]+=1
    print(len(by_company),'companies',sum(bool(c['hit']) for c in by_company.values()),'with a hit')

if __name__=='__main__':
    rows=list(csv.reader(open('predictions.csv')))[1:]
    if len(sys.argv)>1:
        pack(sys.argv[1], rows)
    verify(rows)
