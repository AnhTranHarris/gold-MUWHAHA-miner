import os,sys,json
from pathlib import Path
import numpy as np,pandas as pd
P,O,W=map(Path,sys.argv[1:4]); Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);D=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]);
# Predecessor-only inputs. All quantities dimensionless; no post-entry feature or reference identity.
def basis(r,q,s,extended):
 x=r['x']; sign=1 if s==0 else -1; F=[np.ones(len(r),np.float32)]; names=['constant'];
 def add(name,a):F.append(np.asarray(np.clip(a,-6,6),dtype=np.float32));names.append(name)
 re=[];pos=[]; vol=[]; eff=[];spread=np.maximum(1,x[:,226-1]) # actual spread offset 225
 spread=np.maximum(1,x[:,225]);
 for k in range(12 if extended else 8):
  z=x[:,16*k:16*(k+1)]; up=np.expm1(np.minimum(z[:,2]+0,25))+np.expm1(np.minimum(z[:,4],25));dn=np.expm1(np.minimum(z[:,3],25))+np.expm1(np.minimum(z[:,5],25));scale=np.sqrt(up+dn)+spread+2; d=-sign*(z[:,0]+z[:,1])/scale; e=-sign*(z[:,6]+z[:,7])/2; loc=(1-(z[:,8]+z[:,9])/2) if s==0 else (z[:,8]+z[:,9])/2;v=np.log1p(np.sqrt(up+dn)/(spread+2));asym=sign*(up-dn)/(up+dn+1); re.append(d);pos.append(loc);vol.append(v);eff.append(e)
  for n,a in [('pullback',d),('efficiency',e),('extreme',loc),('semivariance',asym),('pressure',sign*z[:,12]),('activity',v),('pullback_near_extreme',np.maximum(d,0)*loc),('recovery_contrast',d*asym)]:add(f'{n}_{k}',a)
 for a,b in [(0,2),(1,4),(2,6),(4,7)]+([(6,9),(8,11)] if extended else []):
  add(f'reversal_curvature_{a}_{b}',re[b]-re[a]);add(f'compression_{a}_{b}',(re[b]-re[a])*pos[b]);add(f'countertrend_{a}_{b}',re[a]*re[b]);add(f'activity_change_{a}_{b}',vol[a]-vol[b]);
 for k in range(4):
  j=192+5*k;add(f'intrinsic_trend_{k}',sign*x[:,j]);add(f'intrinsic_pivot_{k}',sign*x[:,j+1]/(spread+20*(2**k)));add(f'intrinsic_extreme_{k}',sign*x[:,j+2]/(spread+20*(2**k)));add(f'intrinsic_age_{k}',x[:,j+3]/10)
 add('spread',np.log1p(spread)/4);add('hour_sin',x[:,223]);add('hour_cos',x[:,224]);add('last_quote_age',x[:,226]/8)
 if extended:
  d=r['f']-1; b=q['b'];a=q['a'];mid=(b[d].astype(np.float32)+a[d])/2;sp=a[d]-b[d];
  for lag in [1,2,4,8,16,32,64]:
   i=np.maximum(d-lag,0);old=(b[i].astype(np.float32)+a[i])/2;den=spread+np.sqrt(lag)*4;u=sign*(mid-old)/den;add(f'event_return_{lag}',u);add(f'event_spread_change_{lag}',(sp-(a[i]-b[i]))/(spread+2));add(f'event_recovery_{lag}',u*re[2]);
  for l in [4,16,64]:
   prev=np.maximum(d-l,0);half=np.maximum(d-l//2,0);p=(b[prev].astype(np.float32)+a[prev])/2;h=(b[half].astype(np.float32)+a[half])/2;den=spread+np.sqrt(l)*4;acc=sign*(mid-2*h+p)/den;add(f'event_curvature_{l}',acc);add(f'event_reversal_{l}',np.maximum(acc,0)*np.maximum(re[2],0));
  # Current quote and preceding quotes only: ordered path area between bid and ask revisions.
  for n in [8,32]:
   B=np.zeros(len(r),np.float32);A=B.copy();area=B.copy();turn=B.copy();last=B.copy();
   for k in range(n,0,-1):
    p=np.maximum(d-k,0);i=np.maximum(d-k+1,0);db=b[i]-b[p];da=a[i]-a[p];area+=B*da-A*db;B+=db;A+=da;step=sign*(db+da);turn+=(step>0)&(last<0);last=np.where(step!=0,step,last)
   add(f'ordered_area_{n}',sign*area/(spread+4*np.sqrt(n))**2);add(f'rejection_turns_{n}',turn/n);add(f'ordered_quote_return_{n}',sign*(B+A)/(spread+4*np.sqrt(n)))
  for k in range(2):
   j=213+5*k;add(f'mature_peak_{k}',np.arcsinh(x[:,j]/100));add(f'mature_win_{k}',x[:,j+1]);add(f'mature_exclusive_{k}',x[:,j+4])
 return np.ascontiguousarray(np.column_stack(F)),names
# Weighted ridge closed-form separately for each side. Distinct sufficient stats for imitation vs native economic evidence.
def get(m):return np.memmap(W/'work'/f'rows{m:02}.bin',D,'r'),np.memmap(W/'raw'/f'month{m:02}.bin',Q,'r')
def fit(extended):
 stats={}; names=None
 for m in range(1,5):
  r,q=get(m);y=r['y'][:,:,0]; valid=(r['complete']==1)&(r['gap']<=2000); ex=(y[:,0]>0)^(y[:,1]>0); df=pd.read_csv(P/f'AOVL30_reference_{m:02}.csv.gz');ref=r['kind']==0;assert np.array_equal(r['id'][ref],df.original_row); teacher=np.zeros((len(r),2));wt=np.ones(len(r));teacher[ref,0]=(df.side=='BUY').to_numpy();teacher[ref,1]=(df.side=='SELL').to_numpy();wt[ref]=1+2*((df.hold<=30000)&(df.net>=100)&(df.net>=.8*df.same_peak)).to_numpy();
  for s in range(2):
   X,names=basis(r,q,s,extended); target=(y[:,s]>0).astype(np.float32);utility=np.tanh((y[:,s]-y[:,1-s])/200); target2=.65*target+.35*(utility+1)/2
   for typ,mask,t,w in [('ledger',valid&ref&ex,target2,1+np.minimum(np.abs(y[:,s]-y[:,1-s])/400,2)),('imitation',valid&ref,teacher[:,s],wt),('native',valid&~ref&ex,target2,np.ones(len(r))),('economic',valid&~ref,np.tanh(np.load(W/'work'/f'exec{m:02}.npz')['net'][:,s,1]/100),np.ones(len(r)))]:
    mask=mask&np.isfinite(t)&np.isfinite(w); xx=X[mask];ww=np.sqrt(w[mask]).astype(np.float32); xx*=ww[:,None]; yy=t[mask]*ww; z=(typ,s);g=xx.T@xx;h=xx.T@yy;cnt=len(xx);prev=stats.get(z);stats[z]=(g,h,cnt) if prev is None else (prev[0]+g,prev[1]+h,prev[2]+cnt)
  print('fit sums',extended,m,flush=True)
 co={};receipt={}
 for (typ,s),(g,h,n) in stats.items():
  reg=np.eye(len(h))*n*.001;reg[0,0]=0;co[f'{typ}_{s}']=np.linalg.solve(g.astype('d')+reg,h.astype('d')).astype('f');receipt[f'{typ}_{s}']=n
 np.savez(O/f'coeff_{extended}.npz',names=np.array(names),**co);(O/f'fit_{extended}.json').write_text(json.dumps(receipt,indent=2));return co
# fit once, then calibrate and score without refitting.
if __name__=='__main__' and sys.argv[-1]=='fit':
 for ext in [False,True]:fit(ext)
elif __name__=='__main__':
 for m in range(1,10):
  r,q=get(m);data={}
  for ext in [False,True]:
   c=np.load(O/f'coeff_{ext}.npz');
   for s in range(2):
    X,names=basis(r,q,s,ext); assert np.array_equal(c['names'],names)
    for typ in ['ledger','imitation','native','economic']:data[f'{ext}_{typ}_{s}']=X@c[f'{typ}_{s}']
  np.savez(O/f'tmp_scores{m:02}.npz',**data);print('score',m,flush=True)
