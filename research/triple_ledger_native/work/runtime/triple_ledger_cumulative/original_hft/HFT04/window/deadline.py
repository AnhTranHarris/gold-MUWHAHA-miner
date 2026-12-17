"""Independent timer-driven deadline replay. No future quote used to schedule request."""
import run04 as U
import numpy as np,pandas as pd,json,sys
D,V,R=U.D,U.V,U.R

def timer(q,g,f,s,r,ms,lat):
 t=q['t'];rr=f+np.maximum(r,0);safe=np.clip(rr,0,len(q)-1);deadline=t[f]+ms;qr=(r>0)&(rr<len(q))&(t[safe]<deadline);rt=np.where(qr,t[safe],deadline);start=np.where(qr,rr+1,np.searchsorted(t,rt,side='right'));e=np.maximum(start,np.searchsorted(t,rt+lat,side='left'));ee=np.clip(e,0,len(q)-1);age=t[ee]-t[f];covered=(e<len(q))&(g[ee]==g[f]);known=covered&(age<30000);late=covered&(age>=30000);cash=np.where(s==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2);return cash,known,late,age,~qr,rt,e,covered

def main(m,ci=0):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);z=np.load(D/f'req_{m}_{ci}_2.npz');ix=z['ix'];f,s,r=f[ix],s[ix],r[ix];rows=[];checks=0
 for l in U.LAT:
  base=timer(q,g,f,s,r,24500,l)
  for ms in [24500,26000,26500,27000,28000]:
   v,k,late,age,used,rt,e,covered=timer(q,g,f,s,r,ms,l);common=k&base[1];rows.append(dict(month=m,ci=ci,lat=l,cutoff_ms=ms,n=len(f),known=int(k.sum()),late=int(late.sum()),unresolved=int((~covered).sum()),timer=int(used.sum()),max_fill_ms=int(age[k].max()) if k.any() else 0,cash=int(v[k].sum()),delta=int((v-base[0])[common].sum()),large=int((k&(v>=200)).sum()),large_lost=int((common&(base[0]>=200)&(v<200)).sum()),large_gain=int((common&(base[0]<200)&(v>=200)).sum()),grosswin=int(v[k&(v>0)].sum()),grossloss=int(v[k&(v<=0)].sum())))
   for i in np.random.default_rng(m+ci).choice(len(f),min(20,len(f)),replace=False):
    req=f[i]+r[i];qrequest=r[i]>0 and req<len(q) and q['t'][req]<q['t'][f[i]]+ms;tt=int(q['t'][req] if qrequest else q['t'][f[i]]+ms);j=req+1 if qrequest else np.searchsorted(q['t'],tt,side='right');whileguard=0
    while j<len(q) and q['t'][j]<tt+l:j+=1
    assert j==e[i] and tt==rt[i];ok=j<len(q) and not np.any(np.diff(q['t'][f[i]:j+1])>2000);assert ok==covered[i];assert bool(k[i])==(ok and q['t'][j]-q['t'][f[i]]<30000);checks+=1
 pd.DataFrame(rows).to_csv(D/f'deadline_{m}_{ci}.csv',index=False);(D/f'deadline_qa_{m}_{ci}.json').write_text(json.dumps(dict(checks=checks)));print('DEADLINE',m,ci,len(f),checks,flush=True)
if __name__=='__main__':main(int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 0)
