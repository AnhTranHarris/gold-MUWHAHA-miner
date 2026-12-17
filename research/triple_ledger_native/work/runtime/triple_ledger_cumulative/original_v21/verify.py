import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import numpy as np,pandas as pd,subprocess,sys,hashlib
from research import load,O,T,V20,payload,forecast_metrics

def decode(z,name,j):
 if name+'_i' in z:return z[name+'_i'],z[name+'_s'],z[name+'_k'] if name+'_k' in z else np.zeros(len(z[name+'_i']),'i1')
 a=z[name];return j[a>=0],a[a>=0],np.zeros(np.sum(a>=0),'i1')
def verify(m):
 r,p,q=load(m);n=len(r);j=np.flatnonzero((p>=0).any(1));f=r['f'];d=np.load(V20/f'decisions{m}.npz')['d'];assert np.array_equal(d[0],f-1)
 sources=[];fills=[]
 for typ,prefix in [('distribution',''),('renewal','renewal_')]:
  z=np.load(O/f'{prefix}decisions{m}.npz');assert np.array_equal(z['f'],f[j]);df=pd.read_csv(O/f'{prefix}monthly_{m}.csv');sources.append((typ,z,df))
  for row in df.itertuples():
   i,s,k=decode(z,f'{row.schedule}_{row.model}',j);fills.append(d[k,i]+1)
 fill=np.unique(np.concatenate(fills));fill.astype('i4').tofile(T/'qa.f');subprocess.run([str(T/'audit'),f'/tmp/aovl16/raw/month{m:02}.bin',str(T/'qa.f'),str(T/'qa.g')],check=True,stdout=subprocess.DEVNULL);g=np.fromfile(T/'qa.g','i4').reshape(-1,3);assert len(g)==len(fill)
 # Reconstruct clock for every selected delayed fill and all original candidate identities.
 comp=0;count=0;stress=[];attrib=[];stchecks=0
 for typ,z,df in sources:
  for row in df.itertuples():
   i,s,k=decode(z,f'{row.schedule}_{row.model}',j);di=d[k,i];fi=di+1;assert len(np.unique(i))==len(i)==len(np.unique(fi));assert np.isin(s,[0,1]).all();assert np.isin(k,[0,1]).all();assert (q['t'][fi]-q['t'][di]<=2000).all();assert (q['t'][di]-r['dt'][i]<=2000).all();order=np.argsort(di);end=np.sort(q['t'][fi]+30000);assert (np.arange(len(i))-np.searchsorted(end,q['t'][di[order]],'left')).max(initial=0)<3
   h=k==1
   if h.any():
    b=d[0,i[h]];expect=np.minimum(np.minimum(b+4,len(q)-1),np.searchsorted(q['t'],q['t'][b]+250,'left'));expect=np.maximum(b+1,expect);assert np.array_equal(di[h],expect);stchecks+=int(h.sum())
   G=g[np.searchsorted(fill,fi)];v=G[:,0]>0;Y=G[np.arange(len(i)),1+s];U=G[np.arange(len(i)),2-s];w=v&(Y>0);ex=v&((Y>0)!=(U>0));b=s==0;actual=dict(trades=len(i),wins=int(w.sum()),net_cents=int(Y[v].sum(dtype='i8')),strict=int(v.sum()),unknown=int((~v).sum()),losses=int((v&(Y<0)).sum()),zero=int((v&(Y==0)).sum()),gross_profit=int(Y[w].sum(dtype='i8')),gross_loss=int(Y[v&(Y<0)].sum(dtype='i8')),exclusive=int(ex.sum()),exclusive_correct=int((ex&w).sum()),regret=int(np.maximum(U[v]-Y[v],0).sum(dtype='i8')),buy_trades=int(b.sum()),buy_wins=int((b&w).sum()),buy_net=int(Y[b&v].sum(dtype='i8')),sell_trades=int((~b).sum()),sell_wins=int((~b&w).sum()),sell_net=int(Y[~b&v].sum(dtype='i8')),stage1=int(h.sum()),stage2=0,new=int((p[i,row.schedule]<0).sum()),lost=int((p[:,row.schedule]>=0).sum()-(p[i,row.schedule]>=0).sum()),changed=int(((p[i,row.schedule]>=0)&(p[i,row.schedule]!=s)).sum()))
   for a,val in actual.items():assert int(getattr(row,a))==val,(m,typ,row.model,row.schedule,a,getattr(row,a),val)
   if row.model=='parent':assert np.array_equal(i,np.flatnonzero(p[:,row.schedule]>=0));assert np.array_equal(s,p[i,row.schedule]);assert not h.any()
   count+=1;comp+=len(actual)
   for cost in [0,10,20]:stress.append(dict(month=m,workflow=typ,schedule=row.schedule,model=row.model,cost=cost,trades=len(i),wins=int((v&(Y>cost)).sum()),net_cents=int((Y[v]-cost).sum(dtype='i8'))))
   if typ=='distribution' and row.model in ['R138_buy','R139_sell','R141_cooperative','R141_agree','R141_full_compete']:
    old=p[i,row.schedule];flip=(old>=0)&(old!=s)&v;oldy=G[np.arange(len(i)),1+np.maximum(old,0)];
    for side in [0,1]:
     a=flip&(s==side);attrib.append(dict(month=m,schedule=row.schedule,model=row.model,destination=side,known_flips=int(a.sum()),rescues=int((a&(oldy<=0)&(Y>0)).sum()),damage=int((a&(oldy>0)&(Y<=0)).sum()),net_cents=int((Y[a]-oldy[a]).sum(dtype='i8'))))
 # Compare cached 30s peaks at all strict candidates plus independently selected quote paths (union of executed fills).
 raw_orig=np.searchsorted(f,fill);safe=np.minimum(raw_orig,n-1);ok=f[safe]==fill;ix=safe[ok];assert np.array_equal(r['valid'][ix]>0,g[ok,0]>0);strict=ok&(g[:,0]>0);assert np.array_equal(r['y'][safe[strict]],g[strict,1:]);
 pd.DataFrame(stress).to_csv(O/f'stress_{m}.csv',index=False);pd.DataFrame(attrib).to_csv(O/f'attribution_{m}.csv',index=False);pd.DataFrame([dict(month=m,unique_raw_paths=len(fill),scorecards=count,metric_comparisons=comp,delayed_clock_checks=stchecks,raw_original_checks=int(ok.sum()))]).to_csv(O/f'verification_{m}.csv',index=False);print('verified',m,len(fill),count,comp,flush=True)
if __name__=='__main__':verify(int(sys.argv[1]))
