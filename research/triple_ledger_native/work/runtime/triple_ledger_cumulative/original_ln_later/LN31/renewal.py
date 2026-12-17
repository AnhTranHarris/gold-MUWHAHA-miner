"""Marked renewal prior, learned offline; inference reads only causal scores and own state."""
import sys, json, numpy as np, pandas as pd, numba as nb
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN30_REMEDIATION'));import research as old
from study import EX
R=P/'results';B=np.array([0,1000,3000,5000,10000,20000,30000,45000,60000,90000,180000,300000],dtype='i8')
# Kaplan-style piecewise exponential hazard. Gap > 300s is right-censored, not a zero-rate market.
exposure=np.zeros(len(B)-1);n=np.zeros(len(B)-1);same=np.zeros(len(B)-1)
for m in range(1,10):
 a=old.ref(m);g=np.diff(a[:,2]);s=a[1:,4]==a[:-1,4]
 for k,(l,r) in enumerate(zip(B[:-1],B[1:])):
  exposure[k]+=np.clip(g-l,0,r-l).sum()/1000.;hit=(g>=l)&(g<r);n[k]+=hit.sum();same[k]+=(hit&s).sum()
h=(n+10)/(exposure+500);rel=np.clip(h/(n.sum()/exposure.sum()),.1,4);ps=(same+20)/(n+40)
params=dict(bins=B.tolist(),count=n.tolist(),exposure_seconds=exposure.tolist(),hazard_per_second=h.tolist(),relative_hazard=rel.tolist(),same_side=ps.tolist());(R/'renewal_prior.json').write_text(json.dumps(params,indent=2));print('hazards',params,flush=True)
@nb.njit(cache=True)
def run(t,p,th,cd,aw,dw,soft,rel,ps,B):
 j=np.empty(len(t),np.int32);s=np.empty(len(t),np.int8);score=np.empty(len(t),np.float32);last=-10**15;conf=0.;nn=0
 for i in range(len(t)):
  gap=t[i]-last
  if gap<cd:continue
  buy=float(p[i,0]);sell=float(p[i,1]);
  if gap<B[-1]:
   k=np.searchsorted(B,gap,side='right')-1
   g=rel[k]**aw;pb=.5+(.5-ps[k])*(-conf)
   # prev signed posterior conf; +1 for buy, so future buy prob = ps if conf=1
   buy*=g*(2*pb)**dw;sell*=g*(2*(1-pb))**dw
  v=max(buy,sell)
  if v>=th:
   side=1 if buy>=sell else -1;last=t[i];j[nn]=i;s[nn]=side;score[nn]=v;nn+=1
   # hard admission state or uncertain latent polarity from pre-renewal market score.
   conf=(float(p[i,0])-float(p[i,1]))/(1e-10+float(p[i,0])+float(p[i,1])) if soft else float(side)
 return j[:nn],s[:nn],score[:nn]
A=[]
for m in range(5,10):
 z=np.fromfile(P.parent/'LN29/work'/f'expert{m:02}.bin',EX);a=old.ref(m);t=z['t'].copy();f=z['f'].copy();p=z['q'].copy();c=old.cal(t,f);ac=a[a[:,2]//old.DAY%5==0];A.append((m,t,f,p,c,a,ac))
cap=sum(len(z[-1]) for z in A);rows=[]
# Small, hypothesis-based set; compare against unchanged score pool. No parent credits.
for aw,dw,soft in [(0,0,0),(0,.5,0),(0,1,1),(.5,0,0),(1,0,0),(.5,.5,1),(.5,1,0),(1,.5,1),(1,1,0)]:
 for cd in (500,1500):
  lo=0.;hi=4.
  for _ in range(22):
   th=(lo+hi)/2;count=sum(len(run(t[c],p[c],th,cd,aw,dw,soft,rel,ps,B)[0]) for _,t,f,p,c,a,ac in A);lo,hi=(th,hi) if count>cap else (lo,th)
  for m,t,f,p,c,a,ac in A:
   j,s,sc=run(t,p,hi,cd,aw,dw,soft,rel,ps,B);mc,ds,_=run(t[c],p[c],hi,cd,aw,dw,soft,rel,ps,B);mp=old.match(f[j],s,a);mm=old.match(f[c][mc],ds,ac);rows.append(dict(month=m,arrival_weight=aw,direction_weight=dw,soft=soft,cooldown=cd,threshold=hi,reference=len(a),proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(mc),cal_correct=int((mm>=0).sum())))
 print('variant',aw,dw,soft,flush=True)
df=pd.DataFrame(rows);df.to_csv(R/'renewal_ablation.csv',index=False);g=df.groupby(['arrival_weight','direction_weight','soft','cooldown'])[['proposals','correct','cal_proposals','cal_correct']].sum();print(g.to_string(),flush=True);best=g.cal_correct.idxmax();aw,dw,soft,cd=best;th=df[(df.arrival_weight==aw)&(df.direction_weight==dw)&(df.soft==soft)&(df.cooldown==cd)].threshold.iloc[0];(R/'renewal_selected.json').write_text(json.dumps(dict(arrival_weight=aw,direction_weight=dw,soft=int(soft),cooldown=int(cd),threshold=th,**{k:int(v) for k,v in g.loc[best].items()})))
for m,t,f,p,c,a,ac in A:
 j,s,sc=run(t,p,th,cd,aw,dw,soft,rel,ps,B);mp=old.match(f[j],s,a);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s,score=sc,target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'renewal_proposals{m:02}.csv.gz',index=False,compression='gzip')
