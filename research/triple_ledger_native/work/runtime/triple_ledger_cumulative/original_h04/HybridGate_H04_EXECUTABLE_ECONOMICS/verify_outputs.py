import hashlib,zipfile
from research import *
checks=[]
# Verify the H01 reference files actually read by H04 against the original sealed archive.
with zipfile.ZipFile(B/'HybridGate_H01_CAUSAL_LIFECYCLE_RESEARCH_20261128.zip') as z:
 n=next(n for n in z.namelist() if n.endswith('SHA256SUMS')); pre=n[:-10]; manifest={k.lstrip('*'):h for h,k in (line.split(maxsplit=1) for line in z.read(n).decode().splitlines())}
 for m in range(1,10):
  k=f'decisions_{m:02}.npz'; assert hashlib.sha256((H1/k).read_bytes()).hexdigest()==manifest[k]
for m in range(1,10):
 for fn in [f'completed_{m}.json',f'micro_completed_{m}.json']:
  a=json.loads((D/fn).read_text());a=a.get('sha256',a)
  for k,h in a.items():assert hashlib.file_digest(open(D/k,'rb'),'sha256').hexdigest()==h,(m,k)
 q=raw(m); t=q['t'];qg=np.flatnonzero(np.diff(t)>2000)+1
 for config in CONFIGS:
  _,f,s,r=read(m,config); key=config.replace(' ','_'); b=q['b'];a=q['a'];base=pd.read_csv(D/f'month_{m}.csv');micro=pd.read_csv(D/f'micro_month_{m}.csv')
  def independent(rq,tp):
   idx=f+rq.astype(np.int64);proxy=tp!=NA; e=idx+1-proxy.astype('i8');valid=(rq>0)&(e<len(q));e=np.clip(e,0,len(q)-1);valid &= (t[e]-t[f]<=30000)&(np.searchsorted(qg,e,side='right')==np.searchsorted(qg,f,side='right'));v=np.where(s==1,b[f].astype('i8')-a[e]-2,b[e].astype('i8')-a[f]-2);v[proxy]=tp[proxy];return v,valid
  bv,bk=independent(r,np.full(len(f),NA))
  for typ,table in [('decisions',base),('micro_decisions',micro)]:
   with np.load(D/f'{typ}_{m}.npz') as z:
    pols=table[table.config==config].policy.unique()
    for p in pols:
     prefix=f'{key}__{p}';rq=z[prefix+'__request'] if typ=='decisions' else z[prefix];tp=z[prefix+'__target'] if typ=='decisions' else np.full(len(f),NA);v,k=independent(rq,tp);assert (rq[k]>0).all();
     for sd in [-1,0,1]:
      row=table[(table.config==config)&(table.policy==p)&(table.side==sd)].iloc[0];mask=np.ones(len(f),bool) if sd<0 else s==sd;ok=k&mask;common=ok&bk;vals=[mask.sum(),ok.sum(),(ok&(v>0)).sum(),v[ok].sum(),(ok&(v<=-200)).sum(),(ok&(v<=-500)).sum(),common.sum(),(v[common]-bv[common]).sum(),(mask&bk&~k).sum()];cols=['n','known','wins','net_cents','loss2','loss5','common','delta_cents','unresolved_added'];assert np.array_equal(vals,row[cols].to_numpy(dtype='i8')),(m,config,p,sd,vals,row[cols]);checks.append((m,config,typ,p,sd,len(cols)))
 print('verified',m,flush=True)
pd.DataFrame(checks,columns=['month','config','workflow','policy','side','metrics']).to_csv(D/'independent_regrade.csv',index=False); print('scorecards',len(checks),'checks',sum(x[-1] for x in checks))
