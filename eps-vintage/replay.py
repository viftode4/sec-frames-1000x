"""Forecast the next filing for a given EPS period. Python 3, stdlib."""
import csv, json, sys, zipfile
from collections import Counter, defaultdict
from decimal import Decimal as D, ROUND_HALF_UP

TAGS = [('EarningsPerShareBasic','USD/shares'), ('NetIncomeLoss','USD'),
        ('WeightedAverageNumberOfSharesOutstandingBasic','shares')]
decoder = json.JSONDecoder(parse_float=D)
def extract(raw):
    # Fast path for compact SEC JSON. Recheck all candidates with full parsing.
    for tag, unit in TAGS:
        token = b'"'+tag.encode()+b'":'
        i = raw.find(token)
        if i < 0:
            yield []
        else:
            start = i+len(token)
            stop = raw.index(b'}}', start)+2
            yield decoder.decode(raw[start:stop].decode())['units'].get(unit, [])

def index(rows):
    by_period = defaultdict(lambda: defaultdict(set))
    for r in rows:
        if r['form'] in ('10-Q','10-K','10-Q/A','10-K/A') and r.get('start'):
            by_period[r['start'],r['end']][r['filed'],r['accn']].add(D(r['val']))
    return by_period

def single(values):
    return next(iter(values)) if len(values)==1 else None

def predict(eps, income, shares):
    if not eps or not income or not shares or shares<=0:
        return None
    estimate = (income/shares).quantize(D('.01'), rounding=ROUND_HALF_UP)
    if estimate and eps == estimate*1000:
        return estimate

def scan(cik, arrays, counts):
    eps, income, shares = map(index, arrays)
    for period, obs in eps.items():
        first = min(obs)
        if sum(d==first[0] for d,a in obs)>1:
            counts['first_day_tie']+=1
            continue
        e,n,s = [single(t.get(period,{}).get(first,())) for t in (eps,income,shares)]
        if None in (e,n,s) or s<=0:
            continue
        counts['aligned']+=1
        guess = predict(e,n,s)
        later = sorted(k for k in obs if k[0]>first[0])
        day = later[0][0] if later else ''
        following = [k for k in later if k[0]==day]
        actual = single(obs[following[0]]) if len(following)==1 else None
        if actual is not None:
            counts['scorable']+=1
            counts['exact_drop']+=bool(e and e==1000*actual)
        if guess is None:
            continue
        result = ('missing' if not later else 'ambiguous' if actual is None else
                  'hit' if guess==actual else 'repeat' if e==actual else 'other')
        counts[result]+=1
        yield [cik,*period,*first,e,n,s,guess,day,'|'.join(a for d,a in following),actual,result]

def run(path):
    counts=Counter()
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('cik start end filed accession eps income shares forecast next_filed next_accession observed result'.split())
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            cik=int(name[3:-5])
            if cik in (1173420,1806540):
                continue
            counts['companies']+=1
            raw=z.read(name)
            rows=list(scan(cik,extract(raw),counts))
            if rows:
                doc=decoder.decode(raw.decode())
                facts=doc['facts']['us-gaap']
                arrays=[facts[t]['units'][u] for t,u in TAGS]
                if int(doc['cik'])!=cik or rows!=list(scan(cik,arrays,Counter())):
                    raise ValueError(name)
                writer.writerows(rows)
                sys.stdout.flush()
    print(counts,file=sys.stderr)

if __name__=='__main__':
    run(sys.argv[1])
