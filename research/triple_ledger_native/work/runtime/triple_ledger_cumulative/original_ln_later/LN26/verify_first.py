from rank_router import *
f=load_first();g=json.loads((O/'selected.json').read_text())['champion'];qa=[]
for m in range(5,10):
 r=prepare(m);x=augment(r,m);s,w,au=scores(r,x,f);ix=run(r,s,w,au,g);d=pd.read_csv(O/f'{g["name"]}_{m:02}.csv.gz');assert np.array_equal(d.decision_time_msc,r['t'][ix]) and np.array_equal(d.side,r['side'][ix]);k=int(np.searchsorted(r['t'],r['t'][30000],side='left'));rp=sub(r,slice(0,k));xp=augment(rp,m);assert np.array_equal(xp,x[:k]);sp,wp,ap=scores(rp,xp,f);assert np.array_equal(sp[g['name']],s[g['name']][:k]);p=run(rp,sp,wp,ap,g);assert np.array_equal(p,ix[ix<k]);qa.append(dict(month=m,prefix=k,admissions=len(p)))
(O/'prefix_qa.json').write_text(json.dumps(qa,indent=2));print('Cycle 1 prefix QA',qa)
