"""Independent vectorized source prediction and R132 serial-WAIT comparisons.
Recorded January geometry against all archived banks; no later-month performance claim.
"""
import numpy as np,json
from v20_source import OriginalV20,ROOT,WIDTH,COLS,PCOLS
from verify_v19 import route_all

def batch(ref,m,r,p,z,reg,px,q):
 n=len(r);union=(p>=0).any(1);dt=q['t'][z['d']]-r['dt'][None,:];ordinal=z['d']-r['f'][None,:]+1;X=[];scores=[];full=[];gates=[];stat=[]
 for k in range(3):
  x=z[k]['x'];raw=ref.r['raw'](z[k],reg,slice(None));head=np.full((n,3,2,5),np.nan,'f4');sc=np.zeros((n,3,2),'f4');fv=np.zeros((n,2),'f4');ga=np.full((n,2,2),np.nan,'f4')
  if m>=2:
   for c,cols in enumerate(COLS):
    for s in (0,1):
     h=ref.r['pred'](raw[:,cols],ref.h[m][f'{k}_{c}_{s}']);head[:,c,s]=h;sc[:,c,s]=h[:,0]+.15*h[:,1]+.25*h[:,2]+.2*h[:,4]
     if c==2:fv[:,s]=h[:,1]+3*h[:,0]
  if k<2:
   for mode in (0,1):ga[union,mode]=ref.r['pred'](raw[union],ref.g[m][f'{mode}_{k}']) if m>=3 else 0
  scores.append(sc);full.append(fv);gates.append(ga);parts=[x,reg,raw,head.reshape(n,30),sc.reshape(n,6),fv,ga.reshape(n,4)]
  if k==0:
   pp=np.column_stack([px,reg]);ph=np.full((n,3,2,5),np.nan,'f4');ps=np.full((n,3,2),np.nan,'f4');dh=np.full((n,2,2,2),np.nan,'f4');ds=np.full((n,2,2),np.nan,'f4');ps[union]=0;ds[union]=0
   if m>=2:
    for c,cols in enumerate(PCOLS):
     for s in (0,1):
      h=ref.r['pred'](pp[union][:,cols],ref.ph[m][f'score_{c}_{s}']);ph[union,c,s]=h;ps[union,c,s]=h[:,0]+.15*h[:,1]+.25*h[:,2]+.2*h[:,4]
    for mode in (0,1):
     for s in (0,1):
      h=ref.r['pred'](pp[union],ref.ph[m][f'direct_{mode}_{s}']);dh[union,mode,s]=h;ds[union,mode,s]=h[:,0]+.3*h[:,1]
   parts.extend([px,pp,ph.reshape(n,30),ps.reshape(n,6),dh.reshape(n,8),ds.reshape(n,4)])
  else:parts.extend([np.full((n,w),np.nan,'f4') for w in (104,188,30,6,8,4)])
  stat.append(np.column_stack(parts))
 O=np.full((3,n,40),-1,'i4');P=np.ones_like(O,'f4');states=np.zeros((3,n,2),'i4');waits=[]
 for mode in (0,1):
  pa=p[:,mode].astype('i1');active=pa>=0;o=O[:,:,20*mode:20*(mode+1)];pr=P[:,:,20*mode:20*(mode+1)];c=ref.c[m,mode];pc=ref.pc[m,mode];o[0,:,0]=pa
  for j,name in enumerate(('R129_hazard','R130_liquidity','R131_joint')):o[0,:,1+j]=ref.r['correct'](pa,scores[0][:,j],c.loc[name].to_numpy())
  sides=[np.where(active,sc[:,2].argmax(1),-1) if m>=2 else pa for sc in scores];o[0,:,4]=sides[0]
  for k in (1,2):o[k,:,5+(k-1)*2]=pa;o[k,:,6+(k-1)*2]=sides[k]
  th0,th1=c.loc['R132_serial_wait'].to_numpy();g0=gates[0][:,mode];g1=gates[1][:,mode];wait=(g0[:,0]+.25*g0[:,1]>th0)&active;second=(g1[:,0]+.25*g1[:,1]>th1)&active&(dt[1]<1000)&(ordinal[1]<12);o[0,~wait,9]=pa[~wait];o[1,wait&~second,9]=sides[1][wait&~second];o[2,wait&second,9]=sides[2][wait&second];states[0,wait,mode]=1;states[1,wait,mode]=np.where(second[wait],2,3);states[2,wait,mode]=3;waits.append([int(wait.sum()),int((wait&second).sum())])
  for j,name in enumerate(('R134_quality','R134_volume')):
   pr[:,:,10+j]=0;o[0,:,10+j]=pa;pr[0,active,10+j]=1e6;v=full[0];ix=~active&(v.max(1)>c.loc[name,'buy']);o[0,ix,10+j]=v[ix].argmax(1);pr[0,ix,10+j]=v[ix].max(1)
  o[0,:,12]=pa
  for j,name in enumerate(('R133_passage','R133_indicator','R133_cooperative')):o[0,:,13+j]=ref.r['correct'](pa,ps[:,j],pc.loc[name].to_numpy())
  o[0,active,16]=ps[active,2].argmax(1) if m>=2 else pa[active];a=pa.copy();th=pc.loc['R135_direct'].to_numpy()
  for s in (0,1):a[(pa==1-s)&(ds[:,mode,s]>th[s])]=s
  o[0,:,17]=a;flips=(o[0,:,3]!=pa).astype('i4')+(o[0,:,15]!=pa)+(o[0,:,17]!=pa);o[0,:,18]=np.where(flips>0,1-pa,pa);o[0,:,19]=np.where(flips>=2,1-pa,pa)
 Z=np.stack([np.column_stack([s,states[k]]) for k,s in enumerate(stat)]);return Z,O,P,waits

def compare(ref,m,r,p,z,reg,px,q):
 Z,O,Pr,waits=batch(ref,m,r,p,z,reg,px,q);ref.wait.clear();n=len(r);x=np.empty_like(Z,'f8');o=np.empty_like(O);pr=np.empty_like(Pr)
 for k in range(3):
  for i in range(n):
   origin=int(r['f'][i]-1);d=int(z[k]['d'][i]);x[k,i],o[k,i],pr[k,i]=ref.stage(m,origin,d,k,int(r['dt'][i]),int(q['t'][d]),int(q['t'][min(d+1,len(q)-1)]),int(r['pop'][i]),int(z[k]['eligible'][i]),p[i],z[k]['x'][i],reg[i],px[i] if k==0 else np.full(104,np.nan,'f4'))
 np.testing.assert_allclose(x,Z,rtol=5e-5,atol=5e-6,equal_nan=True);np.testing.assert_array_equal(o,O);np.testing.assert_allclose(pr,Pr,rtol=5e-5,atol=5e-6);res=route_all(z['d'],q['t'],z['eligible'],O,Pr);return dict(month=m,coordinates=int(Z.size),offers=int(O.size),serial_wait=waits,routed_admissions=int((res>=0).sum()))

def main():
 a=np.load(ROOT/'v20_fixture_capture.npz');r=a['rows'];p=a['parent'];z=a['stage'];reg=a['reg'];px=a['passage'];q=np.fromfile(ROOT/'quotes.bin',np.dtype([('t','i8'),('b','i4'),('a','i4')]));ref=OriginalV20();results=[]
 for m in range(1,10):
  results.append(compare(ref,m,r,p,z,reg,px,q));print('V20 fixture',results[-1],flush=True)
 # Explicit R132 branch fixture with test-only thresholds, NOT archive calibration or live change.
 m=4
 for mode in (0,1):ref.c[m,mode].loc['R132_serial_wait']=[-np.inf,-np.inf]
 controlled=compare(ref,m,r,p,z,reg,px,q);assert all(x[0]>0 and x[1]>0 for x in controlled['serial_wait']);print('controlled serial WAIT',controlled,flush=True)
 # Reopen actual archived thresholds after fixture; no persisted parameter update.
 (ROOT/'v20_frozen_receipt.json').write_text(json.dumps(dict(status='PASS',months=results,controlled_serial_wait=controlled,fit_called=False,scope='Frozen-bank fixture on January geometry; controlled thresholds only in test object, not historical trading calibration'),indent=2)+'\n')
if __name__=='__main__':main()
