import csv,json,urllib.request,math,collections,sys,time,os
rows=list(csv.DictReader(open('call.csv')))
by=collections.defaultdict(list)
for r in rows: by[r['cik']].append(r)
UA={'User-Agent':'SLIME research sec-frames-check'}
FN=['cik','name','concept','start','end','first_val','first_accn','first_filed','latest_val','latest_accn','latest_filed','ratio','med','verdict','latest_form','first_form']
done=set()
if os.path.exists('judged_all.csv'):
    done={r['cik'] for r in csv.DictReader(open('judged_all.csv'))}
newf=not os.path.exists('judged_all.csv')
o=open('judged_all.csv','a',newline='');w=csv.DictWriter(o,FN);
if newf:w.writeheader()
def m(s):return int(s[:4])*12+int(s[5:7])
for i,(cik,rs) in enumerate(by.items()):
    if cik in done: continue
    try:
        req=urllib.request.Request('https://data.sec.gov/api/xbrl/companyfacts/CIK%010d.json'%int(cik),headers=UA)
        d=json.load(urllib.request.urlopen(req,timeout=60))
    except Exception as e:
        print('fail',cik,e,file=sys.stderr);time.sleep(1);continue
    forms={}
    for tax in d['facts'].values():
        for c in tax.values():
            for l in c['units'].values():
                for f in l: forms[f['accn']]=f.get('form','')
    n=0
    for r in rs:
        c=r['concept'].split(':')[1]
        facts=d['facts'].get('us-gaap',{}).get(c) or d['facts'].get('ifrs-full',{}).get(c)
        if not facts: continue
        vals=[(f['end'],abs(f['val'])) for l in facts['units'].values() for f in l if f['end']!=r['end'] and f['val'] and f.get('form','').startswith(('10-K','10-Q','20-F','40-F'))]
        if len(vals)<3: continue
        vals.sort(key=lambda x:abs(m(x[0])-m(r['end'])))
        near=sorted(v for _,v in vals[:8]);med=near[len(near)//2]
        a,b=abs(float(r['first_val'])),abs(float(r['latest_val']))
        if a==0 or b==0 or med==0: continue
        da,db=abs(math.log10(a/med)),abs(math.log10(b/med))
        w.writerow(dict(r,med=med,verdict='latest_wrong' if da<db-1 else ('first_wrong' if db<da-1 else 'unclear'),latest_form=forms.get(r['latest_accn'],''),first_form=forms.get(r['first_accn'],'')));n+=1
    if n==0: w.writerow({'cik':cik,'verdict':'none'})
    o.flush();time.sleep(0.12)
    if i%50==0: print(i,len(by),file=sys.stderr,flush=True)
print('DONE')
