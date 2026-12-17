import run09 as P
from run09 import np,pd,D,R,V,U,LAT
import json,sys,hashlib

def verify(m):
 q=R.raw(m);g=V.gap(q);t=q['t'];b=q['b'];a=q['a'];rows=[];attr=[]
 for ci in range(4):
  fs=list(D.glob(f'*req_{m}_{ci}_*.npz'))
  if not fs:continue
  f,s,r=V.read(m,R.CF[ci],q,g)
  for p in sorted(fs):
   z=np.load(p);ix=z['ix'];ff=f[ix];ss=s[ix];sc=pd.read_csv(D/(p.stem.replace('req_','score_')+'.csv'));qa=json.loads((D/(p.stem.replace('req_','qa_')+'.json')).read_text());assert R.sha(p)==qa['sha'];out={}
   for nm in sc.policy.unique():
    key={'HFT07':'parent','HFT06':'HFT06'}.get(nm,nm);req=z[key];timer=req<0;rt=t[ff].copy();rt[timer]+=-req[timer]-1;rt[~timer]=t[req[~timer]];assert np.all(rt-t[ff]<=26500);assert np.all(rt>=t[ff]);first=np.searchsorted(t,rt,side='right');first[~timer]=req[~timer]+1;out[nm]=[]
    for lat in LAT:
     e=np.maximum(first,np.searchsorted(t,rt+lat));ee=np.minimum(e,len(t)-1);age=t[ee]-t[ff];covered=(e<len(t))&(g[ee]==g[ff]);known=covered&(age<30000);v=np.where(ss==0,b[ee]-a[ff]-2,b[ff]-a[ee]-2);out[nm].append((v,known,age));row=sc[(sc.policy==nm)&(sc.lat==lat)].iloc[0];assert row.known==known.sum() and row.cash==v[known].sum() and row.late==(covered&~known).sum() and row.unresolved==(~covered).sum();assert row.maxfill==(age[known].max() if known.any() else 0)
   for nm,arr in out.items():
    for l,(v,k,age) in enumerate(arr):
     bv,bk,_=out['strict'][l];pv,pk,_=out['HFT07'][l];u=k&bk;w=k&pk;row=sc[(sc.policy==nm)&(sc.lat==LAT[l])].iloc[0];assert row.delta==(v-bv)[u].sum() and row.parent_delta==(v-pv)[w].sum() and row.lost==(bk&~k).sum() and row.new==(k&~bk).sum();
     for tier in [100,200,300,500,700]:assert row[f'lost{tier}']==(u&(bv>=tier)&(v<tier)).sum() and row[f'gain{tier}']==(u&(bv<tier)&(v>=tier)).sum()
     for tier in [500,700]:assert row[f'parent_lost{tier//100}']==(w&(pv>=tier)&(v<tier)).sum() and row[f'parent_gain{tier//100}']==(w&(pv<tier)&(v>=tier)).sum()
   rows.append(dict(file=p.name,paths=len(ix),scenario_comparisons=len(ix)*len(sc),late=int(sc.late.sum()),unresolved=int(sc.unresolved.sum()),maxfill=int(sc.maxfill.max()),sha=R.sha(p)))
   if ci==0 and p.name in [f'req_{m}_0_2.npz',f'req_{m}_0_3.npz']:
    v,k,age=out['proposal_dual'][0];pv,pk,pa=out['HFT07'][0];bv,bk,ba=out['strict'][0];u=np.flatnonzero(pk&bk&(bv>=500)&(pv<500));
    for i in u:attr.append(dict(month=m,file=p.name,ix=int(ix[i]),parent_cents=int(pv[i]),strict_cents=int(bv[i]),new_cents=int(v[i]),new_known=bool(k[i]),parent_age=int(pa[i]),new_age=int(age[i]),recovered5=bool(k[i] and v[i]>=500),cash_recovered=int(v[i]-pv[i]) if k[i] else 0))
 pd.DataFrame(rows).to_csv(D/f'verify_{m}.csv',index=False);pd.DataFrame(attr,columns=['month','file','ix','parent_cents','strict_cents','new_cents','new_known','parent_age','new_age','recovered5','cash_recovered']).to_csv(D/f'tail_{m}.csv',index=False);print('VERIFIED',m,len(rows),sum(r['scenario_comparisons'] for r in rows),flush=True)

def aggregate():
 tables=[];fr=[];receipts=[]
 for pref,arch in [('', 'peak'),('nl_','nonlinear')]:
  for p in sorted(D.glob(pref+'score_*.csv')):
   tag=p.stem.removeprefix(pref+'score_');r=D/(pref+'req_'+tag+'.npz');q=json.loads((D/(pref+'qa_'+tag+'.json')).read_text());assert R.sha(r)==q['sha'];a=pd.read_csv(p);a['architecture']=arch;tables.append(a);receipts.append(dict(architecture=arch,tag=tag,**q));
  for p in sorted(D.glob(pref+'forecast_*.csv')):
   a=pd.read_csv(p);a['architecture']=arch;fr.append(a)
 a=pd.concat(tables,ignore_index=True);a['population']=np.where(a.ci>0,'feb_transfer',np.where(a.stage==4,'additional_HFT08_blocks',np.where(a.stage==5,'fresh_blocks','matched')));a.to_csv(D/'all_scores.csv',index=False);cols=['architecture','population','ci','policy','lat'];agg={c:('max' if c=='maxfill' else 'sum') for c in a.select_dtypes('number').columns if c not in cols+['month','stage']};a.groupby(cols).agg(agg).reset_index().to_csv(D/'summary.csv',index=False)
 fr=pd.concat(fr,ignore_index=True);fr['population']=np.where(fr.ci>0,'feb_transfer',np.where(fr.stage==4,'additional_HFT08_blocks',np.where(fr.stage==5,'fresh_blocks','matched')));fr['anchor']=fr.anchor.fillna('proposal');f=fr.groupby(['architecture','population','ci','anchor','model'])[['n','peak_mae','time_mae','tail_brier','pred5','obs5','pred7','obs7']].sum().reset_index();
 for c in ['peak_mae','time_mae','tail_brier','pred5','obs5','pred7','obs7']:f[c+'_mean']=f[c]/f.n.replace(0,np.nan)
 f.to_csv(D/'forecast_summary.csv',index=False);pd.DataFrame(receipts).to_csv(D/'evaluation_receipts.csv',index=False);pd.concat([pd.read_csv(p) for p in D.glob('verify_*.csv')],ignore_index=True).to_csv(D/'verification.csv',index=False);pd.concat([pd.read_csv(p) for p in D.glob('tail_*.csv')],ignore_index=True).to_csv(D/'tail_attribution.csv',index=False)
if __name__=='__main__':
 if sys.argv[1]=='aggregate':aggregate()
 else:
  for m in map(int,sys.argv[1:]):verify(m)
