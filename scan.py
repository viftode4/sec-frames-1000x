import zipfile,json,sys,csv
z=zipfile.ZipFile('./companyfacts.zip')
out=csv.writer(open('./hits.csv','w'))
out.writerow('cik name concept start end first_val first_accn first_filed latest_val latest_accn latest_filed ratio'.split())
n=0;hit=0
for nm in z.namelist():
    if not nm.endswith('.json'): continue
    try: d=json.loads(z.read(nm))
    except Exception: continue
    n+=1
    for tax,cs in d.get('facts',{}).items():
        for c,body in cs.items():
            for f in body.get('units',{}).get('USD',[]):pass
            fs=body.get('units',{}).get('USD',[])
            g={}
            for f in fs:
                if f.get('val') in (None,0): continue
                g.setdefault((f.get('start'),f['end']),[]).append(f)
            for k,l in g.items():
                if len(l)<2: continue
                l.sort(key=lambda f:f['filed'])
                e,la=l[0],l[-1]
                if e['filed']==la['filed']: continue
                for o in l[1:]:
                    r=e['val']/o['val']
                    if abs(abs(r)-1000)<1e-6*1000 or abs(abs(r)-.001)<1e-9:
                        out.writerow([d.get('cik',nm),d.get('entityName',''),tax+':'+c,k[0],k[1],e['val'],e['accn'],e['filed'],o['val'],o['accn'],o['filed'],round(r,6)]);hit+=1;break
    if n%1000==0: print(n,hit,flush=True)
print('done',n,hit)
