import csv,json,urllib.request,math,collections,sys,time
rows=list(csv.DictReader(open('c26.csv')))
by=collections.defaultdict(list)
for r in rows: by[r['cik']].append(r)
UA={'User-Agent':'SLIME research sec-frames-check'}
out=[]
for i,(cik,rs) in enumerate(by.items()):
    try:
        req=urllib.request.Request('https://data.sec.gov/api/xbrl/companyfacts/CIK%010d.json'%int(cik),headers=UA)
        d=json.load(urllib.request.urlopen(req,timeout=60))
    except Exception as e:
        print('fail',cik,e,file=sys.stderr);time.sleep(1);continue
    for r in rs:
        c=r['concept'].split(':')[1]
        facts=d['facts'].get('us-gaap',{}).get(c) or d['facts'].get('ifrs-full',{}).get(c)
        if not facts: continue
        # other periods, accession not in the pair
        vals=[]
        for u,l in facts['units'].items():
            for f in l:
                if f['end']!=r['end'] and f['val'] and f.get('form','').startswith(('10-K','10-Q','20-F','40-F')):
                    vals.append((f['end'],abs(f['val'])))
        if len(vals)<3: continue
        # nearest-in-time 6 values
        vals.sort(key=lambda x:abs((int(x[0][:4])*12+int(x[0][5:7]))-(int(r['end'][:4])*12+int(r['end'][5:7]))))
        near=sorted(v for _,v in vals[:8])
        med=near[len(near)//2]
        a,b=abs(float(r['first_val'])),abs(float(r['latest_val']))
        if a==0 or b==0 or med==0: continue
        da,db=abs(math.log10(a/med)),abs(math.log10(b/med))
        out.append(dict(r,med=med,verdict='latest_wrong' if da<db-1 else ('first_wrong' if db<da-1 else 'unclear')))
    time.sleep(0.15)
    if i%50==0: print(i,len(by),file=sys.stderr)
w=csv.DictWriter(open('judged.csv','w'),out[0].keys());w.writeheader();w.writerows(out)
print(collections.Counter(o['verdict'] for o in out))
