import run05 as U
import numpy as np,pandas as pd,json,sys
D=U.D;m=int(sys.argv[1]);q=U.R.raw(m);g=U.V.gap(q);f,s,r=U.V.read(m,U.R.CF[0],q,g);rows=[]
for phase in [0,1]:
 for stage in [0,1]:
  a=np.load(D/(f'req_{m}_0_{stage}.npz' if phase==0 else f'proposal_req_{m}_{stage}.npz'));ix=a['ix'];sc=pd.read_csv(D/(f'score_{m}_0_{stage}.csv' if phase==0 else f'proposal_score_{m}_{stage}.csv'));ff,ss,rr=f[ix],s[ix],r[ix]
  for name in sc.policy.unique():
   req=a[name+'_req'];sel=req!=-999999;quote=sel&(req>=0);timer=sel&(req<0);ref=np.where(quote,req-ff,np.where(timer,-1,rr));ms=np.where(timer,-req-1,U.CUT)
   for l in U.LAT:
    v,k,late,age,used,rt,e,covered=U.T.timer(q,g,ff,ss,ref,ms,l);b=U.T.timer(q,g,ff,ss,rr,U.CUT,l);common=k&b[1];z=sc[(sc.policy==name)&(sc.lat==l)].iloc[0];assert k.sum()==z.known and v[k].sum()==z.cash and (v-b[0])[common].sum()==z.delta
    rows.append(dict(month=m,phase=phase,stage=stage,policy=name,lat=l,n=len(ix),known=int(k.sum()),late=int(late.sum()),unresolved=int((~covered).sum()),max_fill_ms=int(age[k].max()) if k.any() else 0,selected=int(sel.sum()),timer=int(used.sum()),request_after_cutoff=int((rt-q['t'][ff]>26500).sum())))
pd.DataFrame(rows).to_csv(D/f'deadline_qa_{m}.csv',index=False);print('VERIFY',m,len(rows),flush=True)
