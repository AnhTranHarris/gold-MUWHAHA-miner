import run08 as U
import numpy as np,pandas as pd, pathlib,json,hashlib
D=U.D

def aggregate():
 all=[];qa=[]
 for prefix,arch in [('', 'exit_request'),('progress_','proactive'),('guard_','tail_guard')]:
  for p in sorted(D.glob(prefix+'score_*.csv')):
   tag=p.stem.removeprefix(prefix+'score_');r=D/(prefix+'req_'+tag+'.npz');j=json.loads((D/(prefix+'qa_'+tag+'.json')).read_text());assert U.R.sha(r)==j['sha'];a=pd.read_csv(p);a['architecture']=arch;all.append(a);qa.append(dict(architecture=arch,tag=tag,**j))
 a=pd.concat(all,ignore_index=True);a.to_csv(D/'all_scores.csv',index=False)
 a['population']=np.where(a.ci>0,'feb_transfer',np.where(a.stage==4,'new_feb_apr','matched'))
 cols=['architecture','population','ci','policy','lat'];agg={c:('max' if c=='maxfill' else 'sum') for c in a.select_dtypes('number').columns if c not in cols+['month','stage']};a.groupby(cols).agg(agg).reset_index().to_csv(D/'summary.csv',index=False)
 pd.DataFrame(qa).to_csv(D/'evaluation_receipts.csv',index=False)
 f=pd.concat([pd.read_csv(p) for p in D.glob('progress_forecast_*.csv') if p.stem.split('_')[-1].isdigit()]);s=f.groupby(['stage','cushion'])[['n','cross','known_cross','hit1000','pred','weighted_hit']].sum().reset_index();s['retention']=s.hit1000/s.known_cross;s.to_csv(D/'forecast_summary.csv',index=False)

def verify(m):
 q=U.R.raw(m);g=U.V.gap(q);rows=[];attr=[]
 for ci in range(4):
  fs=list(D.glob(f'*req_{m}_{ci}_*.npz'))
  if not fs:continue
  f,s,r=U.V.read(m,U.R.CF[ci],q,g);t=q['t'];b=q['b'];a=q['a']
  for p in fs:
   z=np.load(p);ix=z['ix'];ff=f[ix];ss=s[ix];tag=p.stem.replace('req_','score_');score=pd.read_csv(D/(tag+'.csv'));out={}
   for nm in score.policy.unique():
    req=z[nm];timer=req<0;rt=t[ff].copy();rt[timer]+=-req[timer]-1;rt[~timer]=t[req[~timer]];assert np.all(rt-t[ff]<=26500);first=np.searchsorted(t,rt,side='right');first[~timer]=req[~timer]+1;out[nm]=[]
    for lat in U.LAT:
     e=np.maximum(first,np.searchsorted(t,rt+lat));ee=np.minimum(e,len(t)-1);age=t[ee]-t[ff];covered=(e<len(t))&(g[ee]==g[ff]);known=covered&(age<30000);v=np.where(ss==0,b[ee]-a[ff]-2,b[ff]-a[ee]-2);out[nm].append((v,known,age));row=score[(score.policy==nm)&(score.lat==lat)].iloc[0];assert row.known==known.sum() and row.cash==v[known].sum() and row.late==(covered&~known).sum() and row.unresolved==(~covered).sum();assert row.maxfill==(age[known].max() if known.any() else 0)
   for nm,arr in out.items():
    for l,(v,k,age) in enumerate(arr):
     bv,bk,_=out['strict'][l];u=k&bk;row=score[(score.policy==nm)&(score.lat==U.LAT[l])].iloc[0];assert row.delta==(v-bv)[u].sum() and row.lost==(bk&~k).sum() and row.new==(k&~bk).sum();
     for tier in [100,200,300,500,700]:assert row[f'lost{tier}']==(u&(bv>=tier)&(v<tier)).sum() and row[f'gain{tier}']==(u&(bv<tier)&(v>=tier)).sum()
     if 'parent_delta' in row and pd.notna(row.parent_delta):pv,pk,_=out['parent'][l];assert row.parent_delta==(v-pv)[k&pk].sum()
   rows.append(dict(file=p.name,paths=len(ix),scenario_comparisons=len(ix)*len(score),late=int(score.late.sum()),unresolved=int(score.unresolved.sum()),maxfill=int(score.maxfill.max()),sha=U.R.sha(p)))
   if ci==0 and p.name in [f'req_{m}_0_2.npz',f'req_{m}_0_3.npz']:
    pv,pk,pa=out['parent'][0];bv,bk,ba=out['strict'][0];loss=np.flatnonzero(pk&bk&(bv>=500)&(pv<500));
    for i in loss:attr.append(dict(month=m,file=p.name,ix=int(ix[i]),side=int(ss[i]),parent_cents=int(pv[i]),strict_cents=int(bv[i]),cash_sacrificed=int(bv[i]-pv[i]),parent_fill_age=int(pa[i]),strict_fill_age=int(ba[i])))
 pd.DataFrame(rows).to_csv(D/f'verify_{m}.csv',index=False);pd.DataFrame(attr,columns=['month','file','ix','side','parent_cents','strict_cents','cash_sacrificed','parent_fill_age','strict_fill_age']).to_csv(D/f'tail_attr_{m}.csv',index=False)
 print(m,len(rows),sum(x['scenario_comparisons'] for x in rows),flush=True)
if __name__=='__main__':
 import sys
 if sys.argv[1]=='aggregate':aggregate()
 else:
  for m in map(int,sys.argv[1:]):verify(m)
