"""Controlled branch fixtures only: deliberately construct sufficient prior support.
Uses original frozen R68 coefficients; not market observations or performance evidence.
"""
import numpy as np,json,calendar
from pathlib import Path
from v12_source import OriginalV12,WIDTH
W=Path(__file__).resolve().parent
checks=[]
for mode in (0,1):
 for side in (0,1):
  v=OriginalV12();m=7;g=1;band=0;vol=.1
  # Find an actual archived frozen agreement pattern with positive prior and current predictions.
  fl=((np.arange(1,1024)[:,None]>>np.arange(10))&1).astype(bool);G=np.full(len(fl),g,'i4');SS=np.full(len(fl),band,'i4');VOL=np.full(len(fl),vol,'f4');Z=v.c['basis_meta'](G,SS,VOL,fl)
  a=Z@v.meta[mode,m-1][side];b=Z@v.meta[mode,m][side];p=.7*a[:,0]+.3*a[:,1];q=.7*b[:,0]+.3*b[:,1];ix=np.flatnonzero((p>0)&(q>0));assert len(ix), (mode,side)
  mask=fl[ix[np.argmax(q[ix])]];o=np.full(14,side,'i4');o[1:11][mask]=1-side;assert np.any(o[1:11]!=side)
  parent=np.full(14,side,'i4');parent[7*mode]=1-side # peer R50 opposite, parent R55/R51 unchanged
  x=np.zeros(WIDTH,'f8');x[210]=vol;x[-3]=1-2*side
  Y=np.array([-10,100] if side==0 else [100,-10],'i4');label=np.r_[1,Y,np.zeros(12,'i4')]
  # 150 mature rows in each prior month in identical formation/band/activity; one tail row outside embargo.
  d=0
  for mm in (4,5,6):
   t0=calendar.timegm((2026,mm,1,0,0,0))*1000
   for k in range(151):
    dt=t0+k*1000 if k<150 else t0+200000;v.rows[d]=dict(month=mm,g=g,dt=dt,t=dt+1,decision=d,x=x.copy(),parent=parent.copy(),label=label.copy(),teacher=d+1,out=np.r_[o,o]);d+=1
  r=dict(month=m,g=g,dt=calendar.timegm((2026,m,1,0,0,0))*1000,t=0,decision=d,x=x.copy(),parent=parent.copy(),label=None,teacher=-1)
  # Original R66 and R67 must flip with positive prior support; R68 original frozen weights + calibrated threshold also flip.
  p0=v.prior_peer(m,mode,g,side,parent,x[-3:].astype('f4'));h=v.hierarchy(m,mode,r,o);a=v.agreement(m,mode,r,o)
  assert (p0,h,a)==(1-side,1-side,1-side),(mode,side,p0,h,a)
  # Missing peer advice is not a vote; missing prior month is explicit unknown, not made-up fallback.
  z=parent.copy();z[7*mode]=-1;assert v.prior_peer(m,mode,g,side,z,x[-3:].astype('f4'))==side
  empty=OriginalV12();assert empty.prior_peer(m,mode,g,side,parent,x[-3:].astype('f4'))==-3;assert empty.hierarchy(m,mode,r,o)==-3;assert empty.agreement(m,mode,r,o)==-3
  checks.append(dict(schedule=mode,side=side,peer_flip=int(p0),hierarchy_flip=int(h),meta_flip=int(a),no_peer_fallback=True,missing_prior_explicit=True))
receipt=dict(status='PASS',controlled_branch_cases=checks,nondefault_policy_checks=12,negative_control_checks=16,fit_called=False,scope='Artificial support-threshold branch fixtures, not market data. Frozen R68 coefficient vectors preserved.')
(W/'v12_nondefault_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
