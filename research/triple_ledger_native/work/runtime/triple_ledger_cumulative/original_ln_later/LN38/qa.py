from forensic import *
from develop import read,loadpath
import subprocess
rng=np.random.default_rng(3819);res=[]
for m in range(1,10):
 q=np.memmap(U/f'month{m:02}.bin',Q,'r');idx=np.fromfile(W/f'idx{m:02}.bin','i8');x=np.fromfile(W/f'fx{m:02}.bin','f4').reshape(-1,60);gap=np.r_[0,np.flatnonzero(np.diff(q['t'])>2000)+1];maxerr=0.
 for j in rng.choice(len(idx),100,replace=False):
  i=int(idx[j]);start=int(gap[np.searchsorted(gap,i,side='right')-1]);t=int(q['t'][i]);out=[]
  for h in hs:
   p=max(start,int(np.searchsorted(q['t'][:i+1],t-h,side='right')-1));z=q[p:i+1];b=z['b'].astype('f8');a=z['a'].astype('f8');mid=.5*(a+b);db=np.diff(b);da=np.diff(a);dm=np.diff(mid);span=mid.max()-mid.min();var=np.abs(dm).sum();dt=z['t'][-1]-z['t'][0];delta=mid[-1]-mid[0];area=np.sum((b[:-1]-b[0])*da-(a[:-1]-a[0])*db);integ=np.sum((mid[:-1]-mid[0])*np.diff(z['t']));out.extend([delta/100,delta/(1+var),2*(mid[-1]-mid.min())*2/(1+2*span)-1,span/100,np.sqrt(np.sum(dm*dm))/100,(integ/max(1,dt)-.5*delta)/(1+span),area/(1+var*var),np.abs(dm[db*da>0]).sum()/(1+var),((a[-1]-b[-1])-(a[0]-b[0]))/100,(len(z)-1)/(1+dt/1000)])
  err=float(np.max(abs(np.array(out,'f4')-x[j])));maxerr=max(maxerr,err);assert np.allclose(out,x[j],rtol=2e-6,atol=2e-6),(m,j,err)
 row=dict(month=m,scalar=100,maxerr=maxerr,prefix=0)
 if m in [1,5,9]:
  a,f=read(m);t=np.ascontiguousarray(a['t'][:10000]);cut=int(np.searchsorted(q['t'],t[-1],side='right'));end=min(len(q),cut+1000);q0=q[:end].copy();q0.tofile(W/'prefix_q.bin');q0['b'][cut:]+=12345;q0['a'][cut:]+=12345;q0.tofile(W/'prefix_shock.bin');t.tofile(W/'prefix_t.bin');v=[]
  for nm in ['prefix_q','prefix_shock']:
   subprocess.run([str(W/'base_scan'),str(W/f'{nm}.bin'),str(W/'prefix_t.bin'),str(W/f'{nm}_out.bin')],check=True);v.append(np.fromfile(W/f'{nm}_out.bin','f4').reshape(-1,60))
  assert np.array_equal(v[0],v[1]) and np.array_equal(v[0],loadpath(m,len(a))[:10000]);row['prefix']=len(v[0]);
 res.append(row);print(row,flush=True)
pd.DataFrame(res).to_csv(R/'path_qa.csv',index=False)
