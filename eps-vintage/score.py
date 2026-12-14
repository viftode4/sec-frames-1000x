"""Score frozen forecasts against a newer SEC Company Facts archive."""
import csv, sys, zipfile
from replay import decoder, index, single, D

def score(r, observations):
    period = (r['start'],r['end'])
    series = observations.get(period,{})
    first = (r['filed'],r['accession'])
    if series.get(first) != {D(r['eps'])}:
        return 'source_changed','','',''
    later = sorted(k for k in series if k[0]>r['filed'])
    if not later:
        return 'pending','','',''
    day = later[0][0]
    keys = [k for k in later if k[0]==day]
    actual = single(series[keys[0]]) if len(keys)==1 else None
    accns = '|'.join(k[1] for k in keys)
    if actual is None:
        return 'ambiguous',day,accns,''
    result = ('hit' if actual==D(r['forecast']) else
              'repeat' if actual==D(r['eps']) else 'other')
    return result,day,accns,actual

def run(path):
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('cik start end forecast result filed accession observed'.split())
    with zipfile.ZipFile(path) as z, open('frozen.csv') as f:
        for r in csv.DictReader(f):
            name=f"CIK{int(r['cik']):010d}.json"
            if name not in z.NameToInfo:
                result=('issuer_missing','','','')
            else:
                doc=decoder.decode(z.read(name).decode())
                facts=doc['facts'].get('us-gaap',{}).get('EarningsPerShareBasic',{})
                result=score(r,index(facts.get('units',{}).get('USD/shares',[])))
            writer.writerow([r['cik'],r['start'],r['end'],r['forecast'],*result])

if __name__=='__main__':
    run(sys.argv[1])
