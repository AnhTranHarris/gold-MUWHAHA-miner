import research as a
import numpy as np,pandas as pd
rows=[]
for m in range(2,10):
 q=a.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4')
 with np.load(a.D/f'decisions_{m}.npz') as ds:
  for c in a.CF:
   f,s,r=a.frozen(m,c,q)
   for key in ds.files:
    if not key.startswith(c+'_wide_') or not key.endswith('_ix'):continue
    nm=key[len(c)+6:-3];ix=ds[key];rr=ds[key[:-3]+'_r'];base=r[ix];fs=f[ix];ss=s[ix]
    # Classify changed requests; an unavailable extension is not interpreted as earlier.
    action=np.where(rr<0,'unavailable',np.where(base<=0,'new_request',np.where(rr<base,'earlier','later')))
    for lat in a.LAT:
     bv,bk=a.grade(q,gap,fs,ss,base,lat);v,k=a.grade(q,gap,fs,ss,rr,lat)
     for act in ['earlier','later','new_request','unavailable']:
      z=action==act;cm=z&bk&k
      rows.append(dict(month=m,config=c,policy=nm,lat=lat,action=act,n=int(z.sum()),common=int(cm.sum()),delta=int((v[cm]-bv[cm]).sum()),lost=int((z&bk&~k).sum()),new=int((z&~bk&k).sum()),rescue=int((cm&(bv<=0)&(v>0)).sum()),damage=int((cm&(bv>0)&(v<=0)).sum())))
 print('attributed',m,flush=True)
res=pd.DataFrame(rows);res.to_csv(a.D/'action_attribution_all.csv',index=False);out=res.groupby(['config','policy','lat','action'],as_index=False).sum(numeric_only=True).drop(columns='month');out.to_csv(a.D/'action_attribution_summary.csv',index=False)
# Exact reconciliation with decision summary, including unknowns
s=pd.read_csv(a.D/'score_summary.csv').query('kind=="wide" and policy!="reference" and not policy.str.endswith("shadow")',engine='python')
c=out.groupby(['config','policy','lat'],as_index=False)[['n','delta','lost','new','rescue','damage']].sum().rename(columns={'n':'changes'})
z=s.merge(c,on=['config','policy','lat'],suffixes=('_score','_attrib'));assert len(z)==len(s)==len(c)
for col in ['changes','delta','lost','new','rescue','damage']:assert np.array_equal(z[col+'_score'],z[col+'_attrib']),col
print('RECONCILED',len(z)*6,'score fields')
print(out.query('config=="R99 broad" and lat==0 and policy.str.endswith("profit")',engine='python')[['policy','action','n','delta','lost']].to_string(index=False))
