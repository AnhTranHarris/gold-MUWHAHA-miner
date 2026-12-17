"""Vectorize the original R5 feature function for one received quote frontier.
Original per-side basis, coefficients, mode arbitration and lifecycle are intact.
No fitting; original fallback on multi-row calls or unusual quote integer range.
"""
from __future__ import annotations
import os,numpy as np
from collections import Counter
from numba import njit
STATS=Counter()
@njit(cache=True)
def ordered(qb,qa,d,n,sign):
 # Original float32 accumulators, int32 price deltas and float64 product;
 # per-step casts, no reassociation or fastmath.
 B=np.float32(0);A=np.float32(0);area=np.float32(0);turn=0;last=0
 for k in range(n,0,-1):
  p=max(d-k,0);i=max(d-k+1,0)
  db=np.int32(qb[i]-qb[p]);da=np.int32(qa[i]-qa[p])
  area=np.float32(np.float64(area)+(np.float64(B)*np.float64(da)-np.float64(A)*np.float64(db)))
  B=np.float32(np.float64(B)+np.float64(db));A=np.float32(np.float64(A)+np.float64(da))
  step=sign*np.int32(db+da);turn+=(step>0 and last<0)
  if step:last=step
 return B,A,area,turn
NAMES={}
def names(extended):
 if extended in NAMES:return NAMES[extended]
 n=['constant']
 for k in range(12 if extended else 8):
  n += [f'{a}_{k}' for a in ('pullback','efficiency','extreme','semivariance','pressure','activity','pullback_near_extreme','recovery_contrast')]
 for a,b in [(0,2),(1,4),(2,6),(4,7)]+([(6,9),(8,11)] if extended else []):
  n += [f'{k}_{a}_{b}' for k in ('reversal_curvature','compression','countertrend','activity_change')]
 for k in range(4):n += [f'{a}_{k}' for a in ('intrinsic_trend','intrinsic_pivot','intrinsic_extreme','intrinsic_age')]
 n += ['spread','hour_sin','hour_cos','last_quote_age']
 if extended:
  for l in (1,2,4,8,16,32,64):n += [f'{a}_{l}' for a in ('event_return','event_spread_change','event_recovery')]
  for l in (4,16,64):n += [f'{a}_{l}' for a in ('event_curvature','event_reversal')]
  for l in (8,32):n += [f'{a}_{l}' for a in ('ordered_area','rejection_turns','ordered_quote_return')]
  for k in range(2):n += [f'{a}_{k}' for a in ('mature_peak','mature_win','mature_exclusive')]
 NAMES[extended]=n;return n
def basis_vector(r,q,s,extended):
 x=r['x'];sign=1 if s==0 else -1;N=12 if extended else 8;z=x[0,:16*N].reshape(N,16)
 # Match original dtype and expression order, vectorizing only across window axis.
 spread=np.maximum(1,x[:,225]);up=np.expm1(np.minimum(z[:,2]+0,25))+np.expm1(np.minimum(z[:,4],25));dn=np.expm1(np.minimum(z[:,3],25))+np.expm1(np.minimum(z[:,5],25));scale=np.sqrt(up+dn)+spread+2
 re=-sign*(z[:,0]+z[:,1])/scale;eff=-sign*(z[:,6]+z[:,7])/2
 pos=(1-(z[:,8]+z[:,9])/2) if s==0 else (z[:,8]+z[:,9])/2
 vol=np.log1p(np.sqrt(up+dn)/(spread+2));asym=sign*(up-dn)/(up+dn+1)
 windows=np.column_stack((re,eff,pos,asym,sign*z[:,12],vol,np.maximum(re,0)*pos,re*asym)).ravel()
 pairs=np.array([(0,2),(1,4),(2,6),(4,7)]+([(6,9),(8,11)] if extended else []))
 a,b=pairs.T;dr=re[b]-re[a];cross=np.column_stack((dr,dr*pos[b],re[a]*re[b],vol[a]-vol[b])).ravel()
 g=x[0,192:212].reshape(4,5);dnm=spread+20*(2**np.arange(4))
 # Original integer scalar additions to float32 spread: dtype float32.
 dnm=dnm.astype('f4')
 gterms=np.column_stack((sign*g[:,0],sign*g[:,1]/dnm,sign*g[:,2]/dnm,g[:,3]/10)).ravel()
 base=np.concatenate((np.ones(1,'f4'),windows,cross,gterms,np.array([np.log1p(spread)[0]/np.float32(4),x[0,223],x[0,224],x[0,226]/np.float32(8)],'f4')))
 if extended:
  d=int(r['f'][0])-1; b=q['b'];a=q['a'];lag=np.array([1,2,4,8,16,32,64],'i4');i=np.maximum(d-lag,0)
  # float32 + int32 original promotes to float64, not integer midpoint.
  mid=(b[d:d+1].astype('f4')+a[d:d+1])/2;sp=a[d:d+1]-b[d:d+1];old=(b[i].astype('f4')+a[i])/2
  den=spread+np.sqrt(lag)*4;u=sign*(mid-old)/den
  event=np.column_stack((u,(sp-(a[i]-b[i]))/(spread+2),u*re[2])).ravel()
  lag=np.array([4,16,64],'i4');prev=np.maximum(d-lag,0);half=np.maximum(d-lag//2,0);p=(b[prev].astype('f4')+a[prev])/2;h=(b[half].astype('f4')+a[half])/2;den=spread+np.sqrt(lag)*4;acc=sign*(mid-2*h+p)/den;curv=np.column_stack((acc,np.maximum(acc,0)*np.maximum(re[2],0))).ravel()
  paths=[]
  for n in (8,32):
   B,A,area,turn=ordered(b,a,d,n,sign);de=spread+4*np.sqrt(n)
   # Original B+A float32 addition before division.
   paths += [sign*np.float32(area)/de[0]**2,np.float32(turn)/np.float32(n),sign*np.float32(np.float32(B)+np.float32(A))/de[0]]
  v=x[0,213:223].reshape(2,5);mature=np.column_stack((np.arcsinh(v[:,0]/100),v[:,1],v[:,4])).ravel()
  base=np.concatenate((base,event,curv,np.asarray(paths),mature))
 return np.ascontiguousarray(np.clip(base,-6,6),dtype='f4').reshape(1,-1),names(extended)
class Basis:
 def __init__(self,old):self.old=old
 def __call__(self,r,q,s,extended):
  if len(r)!=1 or int(r['f'][0])<1 or int(r['f'][0])>len(q):
   STATS['fallback']+=1;return self.old(r,q,s,extended)
  out=basis_vector(r,q,s,extended);STATS['calls']+=1
  if os.getenv('TL_R5_PARITY')=='1':
   ref=self.old(r,q,s,extended)
   np.testing.assert_array_equal(out[0],ref[0],err_msg=f'R5 frontier={r["f"][0]} side={s} extended={extended}')
   assert out[1]==ref[1];STATS['parity']+=1
  return out
def install(ns):
 ns['v3'].basis=Basis(ns['v3'].basis);return STATS
