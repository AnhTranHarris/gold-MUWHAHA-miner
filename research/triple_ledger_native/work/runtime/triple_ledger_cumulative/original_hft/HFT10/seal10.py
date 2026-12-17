import run10 as J
from run10 import D,R,V,np,pd,LAT
import json,sys,hashlib,pathlib

def verify(m):
 q=R.raw(m);g=V.gap(q);t=q['t'];b=q['b'];a=q['a'];rows=[];attr=[]
 for ci in range(4):
  fs=sorted(D.glob(f'*req_{m}_{ci}_*.npz'))
  if not fs:continue
  f,s,r=V.read(m,R.CF[ci],q,g)
  for path in fs:
   z=J.load(path);ix=z['ix'];ff=f[ix];ss=s[ix];sc=pd.read_csv(D/(path.stem.replace('req_','score_')+'.csv'));qa=json.loads((D/(path.stem.replace('req_','qa_')+'.json')).read_text());assert R.sha(path)==qa['sha'];out={}
   for nm in sc.policy.unique():
    key={'HFT07':'parent'}.get(nm,nm);rq=z[key];timer=rq<0;rt=t[ff].copy();rt[timer]+=-rq[timer]-1;rt[~timer]=t[rq[~timer]];assert np.all((rt>=t[ff])&(rt-t[ff]<=26500));first=np.searchsorted(t,rt,side='right');first[~timer]=rq[~timer]+1;out[nm]=[]
    for lat in LAT:
     e=np.maximum(first,np.searchsorted(t,rt+lat));ee=np.minimum(e,len(t)-1);age=t[ee]-t[ff];cov=(e<len(t))&(g[ee]==g[ff]);known=cov&(age<30000);v=np.where(ss==0,b[ee]-a[ff]-2,b[ff]-a[ee]-2);out[nm].append((v,known,age));row=sc[(sc.policy==nm)&(sc.lat==lat)].iloc[0];assert row.known==known.sum() and row.cash==v[known].sum() and row.late==(cov&~known).sum() and row.unresolved==(~cov).sum();assert row.maxfill==(age[known].max() if known.any() else 0)
   for nm,arr in out.items():
    for l,(v,k,age) in enumerate(arr):
     bv,bk,_=out['strict'][l];pv,pk,_=out['HFT07'][l];u=k&bk;w=k&pk;row=sc[(sc.policy==nm)&(sc.lat==LAT[l])].iloc[0];assert row.delta==(v-bv)[u].sum() and row.parent_delta==(v-pv)[w].sum() and row.lost==(bk&~k).sum() and row.new==(k&~bk).sum();
     for tier in [100,200,300,500,700]:assert row[f'lost{tier}']==(u&(bv>=tier)&(v<tier)).sum() and row[f'gain{tier}']==(u&(bv<tier)&(v>=tier)).sum()
     for tier in [500,700]:assert row[f'parent_lost{tier//100}']==(w&(pv>=tier)&(v<tier)).sum() and row[f'parent_gain{tier//100}']==(w&(pv<tier)&(v>=tier)).sum()
   rows.append(dict(file=path.name,paths=len(ix),comparisons=len(ix)*len(sc),late=int(sc.late.sum()),unresolved=int(sc.unresolved.sum()),maxfill=int(sc.maxfill.max()),sha=R.sha(path)))
   if ci==0 and path.name.startswith('cost_req_'):
    pv,pk,_=out['HFT07'][0];bv,bk,_=out['strict'][0];h9,h9k,_=out['HFT09'][0];u=np.flatnonzero(pk&bk&(bv>=500)&(pv<500));
    for i in u:
     row=dict(month=m,stage=int(path.stem.split('_')[-1]),ix=int(ix[i]),parent=int(pv[i]),strict=int(bv[i]),HFT09=int(h9[i]) if h9k[i] else None)
     for nm in ['hurdle','hurdle_source','paired']:
      v,k,_=out[nm][0];row[nm]=int(v[i]) if k[i] else None
     attr.append(row)
 pd.DataFrame(rows).to_csv(D/f'verify_{m}.csv',index=False);pd.DataFrame(attr,columns=['month','stage','ix','parent','strict','HFT09','hurdle','hurdle_source','paired']).to_csv(D/f'tail_{m}.csv',index=False);print('VERIFIED',m,len(rows),sum(r['comparisons'] for r in rows),flush=True)

def aggregate():
 rows=[];fore=[];rec=[]
 for prefix,arch in [('', 'geometry'),('paired_','paired'),('cost_','hurdle')]:
  for p in sorted(D.glob(prefix+'score_*.csv')):
   tag=p.stem.removeprefix(prefix+'score_');req=D/(prefix+'req_'+tag+'.npz');qa=json.loads((D/(prefix+'qa_'+tag+'.json')).read_text());assert R.sha(req)==qa['sha'];a=pd.read_csv(p);a['architecture']=arch;rows.append(a);rec.append(dict(architecture=arch,tag=tag,**qa));
  for p in sorted(D.glob(prefix+'forecast_*.csv')):
   a=pd.read_csv(p);a['architecture']=arch;fore.append(a)
 a=pd.concat(rows,ignore_index=True);a['population']=np.where(a.ci>0,'transfer',np.where(a.stage==6,'fresh','matched'));a.to_csv(D/'all_scores.csv',index=False);cols=['architecture','population','ci','policy','lat'];agg={c:('max' if c=='maxfill' else 'sum') for c in a.select_dtypes('number').columns if c not in cols+['month','stage']};a.groupby(cols).agg(agg).reset_index().to_csv(D/'summary.csv',index=False);pd.DataFrame(rec).to_csv(D/'evaluation_receipts.csv',index=False)
 b=pd.concat(fore,ignore_index=True);b['population']=np.where(b.ci>0,'transfer',np.where(b.stage==6,'fresh','matched'));b.to_csv(D/'forecast_all.csv',index=False);c=b[b.architecture=='hurdle'].groupby(['population','model'])[['n','abs_error','pred','observed','sq_error']].sum().reset_index();c['mae']=c.abs_error/c.n;c['mean_prediction']=c.pred/c.n;c['mean_observed']=c.observed/c.n;c.to_csv(D/'cost_accuracy.csv',index=False)
 c=b[(b.architecture=='paired')&(b.population=='matched')].groupby('model').sum(numeric_only=True).reset_index();c.to_csv(D/'matched_forecast.csv',index=False);pd.concat([pd.read_csv(p) for p in D.glob('verify_*.csv')],ignore_index=True).to_csv(D/'verification.csv',index=False);pd.concat([pd.read_csv(p) for p in D.glob('tail_*.csv')],ignore_index=True).to_csv(D/'tail_attribution.csv',index=False)
 # Explicit allocation check: fresh R99 blocks exclude all archived HFT09 R99 blocks, and same-month matched stages are disjoint.
 alloc=[]
 for m in range(2,10):
  q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[0],q,g);bl=q['t'][f]//1800000;fresh=J.load(D/f'fresh_parent_{m}_0_6.npz')['ix'];old=np.concatenate([J.load(p)['ix'] for p in (D.parent/'HFT09').glob(f'*req_{m}_0_*.npz')]);m2=J.load(D/f'req_{m}_0_2.npz')['ix'];m3=J.load(D/f'req_{m}_0_3.npz')['ix'];assert not np.intersect1d(bl[fresh],bl[old]).size;assert not np.intersect1d(bl[m2],bl[m3]).size;alloc.append(dict(month=m,fresh=len(fresh),matched2=len(m2),matched3=len(m3),fresh_blocks=len(np.unique(bl[fresh])),overlap=0))
 pd.DataFrame(alloc).to_csv(D/'allocation_qa.csv',index=False)
if __name__=='__main__':
 if sys.argv[1]=='aggregate':aggregate()
 else:
  for m in map(int,sys.argv[1:]):verify(m)
