import deadline as T
import run04 as U
import sys,numpy as np,pandas as pd
m=int(sys.argv[1]);q=U.R.raw(m);g=U.V.gap(q);rows=[]
for ci,c in enumerate(U.R.CF):
 f,s,r=U.V.read(m,c,q,g)
 for lat in U.LAT:
  base=T.timer(q,g,f,s,r,24500,lat)
  for ms in [24500,26000,26500,27000,28000]:
   v,k,late,age,used,rt,e,covered=T.timer(q,g,f,s,r,ms,lat);common=k&base[1];rows.append(dict(month=m,ci=ci,lat=lat,cutoff_ms=ms,n=len(f),known=int(k.sum()),late=int(late.sum()),unresolved=int((~covered).sum()),timer=int(used.sum()),max_fill_ms=int(age[k].max()) if k.any() else 0,cash=int(v[k].sum()),delta=int((v-base[0])[common].sum()),large=int((k&(v>=200)).sum()),large_lost=int((common&(base[0]>=200)&(v<200)).sum()),large_gain=int((common&(base[0]<200)&(v>=200)).sum())))
 pd.DataFrame(rows).to_csv(U.D/f'deadline_full_{m}.csv',index=False)
 print('FULL TIMER',m,ci,len(f),flush=True)
