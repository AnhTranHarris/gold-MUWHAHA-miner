"""Frozen source-bank fixtures: vectorized original prediction formulas and batch admission router.
Geometry is recorded January data, NOT later-month trading data. No refit.
"""
import numpy as np,json,ctypes as C
from v19_source import OriginalV19,WIDTH,POLICIES,ROOT,MAIN,PAIR
from verify_v19 import route_all

def batch(ref,m,r,p,z):
 n=len(r);sc=[];ps={};g=np.full((2,2,2,n),-np.inf,'f4');static=[]
 for k in range(3):
  x=z[k]['x'];raw=ref.r['raw'](r,z[k],slice(None));parts=[x,raw]
  if m>=2:
   h=ref.h[m,k];b=ref.r['basis'](raw,h['mu'],h['sd']);heads=[(h[f'W{s}'],h[f'Ac{s}'],h[f'Vi{s}'],h[f'Co{s}'],h[f'pairs{s}']) for s in (0,1)];v=ref.r['predict'](r,z[k],(h['mu'],h['sd'],heads));head=np.column_stack([b@hh for s in (0,1) for hh in heads[s][:4]]);parts.extend([b,head,v.reshape(n,12)])
  else:v=np.full((n,6,2),np.nan,'f4');parts.extend([np.full((n,j),np.nan,'f4') for j in (122,24,12)])
  sc.append(v)
  if k:
   x0=z[0]['x'];fx=np.column_stack([x0,x,x-x0]).astype('f4');parts.append(fx)
   if m>=2:
    h=ref.ph[m,k];b=ref.tr['bfun'](fx,h['mu'],h['sd']);out=np.empty((n,2,2),'f4');hs=[]
    for s in (0,1):
     a=b@h[f'cor{s}'];u=b@h[f'all{s}'];hs.extend([a,u]);out[:,0,s]=a[:,0]+.18*a[:,1];out[:,1,s]=u[:,2]+.12*u[:,3]
    ps[k]=out;parts.extend([b,np.column_stack(hs),out.reshape(n,4)])
   else:parts.extend([np.full((n,j),np.nan,'f4') for j in (294,16,4)])
  else:parts.extend([np.full((n,j),np.nan,'f4') for j in (216,294,16,4)])
  static.append(np.column_stack(parts))
 gates=np.full((n,2,2,2,2),np.nan,'f4')
 if m>=3:
  for mode in (0,1):
   i=np.flatnonzero(p[:,mode]>=0);x=ref.r['raw'](r,z[0],i)
   for k in (1,2):
    for j,tag in enumerate(('main','pair')):
     h=ref.g[m,mode,k,tag];v=ref.r['basis'](x,h['mu'],h['sd'])@h['W'];gates[i,mode,k-1,j]=v;g[mode,k-1,j,i]=v@np.array([1,.25 if j==0 else .2],'f4')
 static=np.stack([np.column_stack([x,gates.reshape(n,16)]) for x in static]);off=np.full((3,n,48),-1,'i4');pr=np.ones(off.shape,'f4')
 for mode in (0,1):
  pa=p[:,mode].astype('i1');i=pa>=0;o=off[:,:,24*mode:24*(mode+1)];pri=pr[:,:,24*mode:24*(mode+1)];c=ref.cal[m,mode];pc=ref.pc[m,mode];o[0,:,0]=pa
  for j in range(4):o[0,:,1+j]=ref.r['correct'](pa,sc[0],j,c.loc[MAIN[1+j]].to_numpy()) if m>=2 else pa
  o[0,i,5]=sc[0][i,0,:].argmax(1) if m>=2 else pa[i]
  for k in (1,2):
   j=6+(k-1)*3;o[k,:,j]=pa;o[k,i,j+2]=sc[k][i,0,:].argmax(1) if m>=2 else pa[i]
   if m<3:o[k,:,j+1]=pa
   elif (m,mode,k) in ref.delay:o[k,:,j+1]=ref.r['correct'](pa,sc[k],0,ref.delay[m,mode,k])
   else:o[:,:,j+1]=-2
   wait=i&(g[mode,k-1,0]>c.loc[f'R124_selective{k}','buy']);o[0,~wait,11+k]=pa[~wait];o[k,wait,11+k]=sc[k][wait,0,:].argmax(1) if m>=2 else pa[wait]
  for j,name in enumerate(('R125_quality','R125_volume')):
   o[0,:,14+j]=pa;pri[0,i,14+j]=1e6
   if m>=2:
    for k in (0,1):
     v=sc[k][:,4,:];ix=~i&(v.max(1)>c.loc[name,'buy']);o[k,ix,14+j]=v[ix].argmax(1);pri[k,ix,14+j]=v[ix].max(1)
  o[0,:,16]=pa
  for k in (1,2):
   j=17+(k-1)*2;a=pa.copy();th=pc.loc[f'R126_update{k}'].to_numpy();
   if m>=2:
    for s in (0,1):a[(pa==1-s)&(ps[k][:,0,s]>th[s])]=s
   o[k,:,j]=a;o[k,:,j+1]=pa
  for j,name in enumerate(('R127_quality','R128_cash','R128_accuracy')):
   gg=g[mode,:,1,:];wait=i&(gg.max(0)>pc.loc[name,'buy']);choose=np.where(gg[0]>=gg[1],1,2);o[0,~wait,21+j]=pa[~wait]
   for k in (1,2):
    take=wait&(choose==k);o[k,take,21+j]=ps[k][take,1,:].argmax(1) if m>=2 else pa[take]
 return static,off,pr,sc

def main():
 a=np.load(ROOT/'v19_fixture_capture.npz');r=a['rows'];z=a['stage'];p=a['parent'];q=np.fromfile(ROOT/'quotes.bin',np.dtype([('t','i8'),('b','i4'),('a','i4')]));d=np.stack([x['d'] for x in z]);el=np.stack([x['eligible'] for x in z]);ref=OriginalV19();res=[]
 # use exact source rows for every frozen bank, offset clocks consistently. Geometry intentionally fixed.
 for m in range(1,10):
  rr=r.copy();offset=(m-1)*31*86400000;rr['dt']+=offset;rr['t']+=offset
  ref.origin.clear();Z,O,Pr,sc=batch(ref,m,rr,p,z);n=len(rr);x=np.empty_like(Z,'f8');o=np.empty_like(O);pr=np.empty_like(Pr)
  for k in range(3):
   for i in range(n):
    origin=int(rr['f'][i]-1);dec=int(z[k]['d'][i]);x[k,i],o[k,i],pr[k,i]=ref.stage(m,origin,dec,k,int(rr['dt'][i]),int(q['t'][dec]+offset),int(q['t'][min(dec+1,len(q)-1)]+offset),int(rr['pop'][i]),int(el[k,i]),p[i],z[k]['x'][i])
  np.testing.assert_allclose(x,Z,rtol=5e-5,atol=5e-6,equal_nan=True);np.testing.assert_array_equal(o,O);np.testing.assert_allclose(pr,Pr,rtol=5e-5,atol=5e-6);res.append(dict(month=m,coordinates=int(Z.size),offers=int(O.size),unavailable_delayed_correction=int((O==-2).sum()),nondefault=int(((O>=0)&(O!=O[0:1])).sum())));print('V19 fixture month',m,res[-1],flush=True)
 # exercise actual original corr_cal routine on bounded earlier-month forecast/label fixture; not historical threshold recovery
 _,_,_,prior=batch(ref,2,r,p,z);cal=[]
 for mode in (0,1):
  for k in (1,2):
   v=ref.calibrate_delay(3,mode,k,z[k],p[:,mode],prior[k]);cal.append(dict(mode=mode,stage=k,thresholds=[str(x) for x in v]))
 Z,O,Pr,_=batch(ref,3,r,p,z);assert not (O==-2).any();ref.origin.clear()
 for k in range(3):
  for i in range(len(r)):
   x,o,pr=ref.stage(3,int(r['f'][i]-1),int(z[k]['d'][i]),k,int(r['dt'][i]),0,0,int(r['pop'][i]),int(el[k,i]),p[i],z[k]['x'][i]);np.testing.assert_array_equal(o,O[k,i])
 (ROOT/'v19_frozen_receipt.json').write_text(json.dumps(dict(status='PASS_FROZEN_AVAILABLE_CONTRACTS',months=res,controlled_delay_calibration_fixture=cal,historical_delay_calibration_recovered=False,fit_called=False,scope='Jan geometry frozen-bank fixture; later-month native chronology not established'),indent=2)+'\n')
if __name__=='__main__':main()
