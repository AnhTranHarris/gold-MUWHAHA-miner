import numpy as np,pandas as pd,subprocess
from pathlib import Path
P=Path(__file__).resolve().parent;W=Path('/tmp/ln39');R=P/'results';U=Path('/tmp/ln35');Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);rng=np.random.default_rng(3905);rows=[]
for m in range(1,10):
 q=np.memmap(U/f'month{m:02}.bin',Q,'r');ix=np.fromfile(f'/tmp/ln38/idx{m:02}.bin','i8');x=np.memmap(W/f'fx{m:02}.bin','f4','r',shape=(len(ix),40));t=np.ascontiguousarray(q['t']);reset=np.r_[0,np.flatnonzero(np.diff(t)>300000)+1];err=0.
 for j in rng.choice(len(ix),100,replace=False):
  i=int(ix[j]);beg=int(reset[np.searchsorted(reset,i,'right')-1]);sec=t[i]//1000;out=[]
  for h in [30,120,300,900,3600]:
   p=max(beg,int(np.searchsorted(t,(sec-h+1)*1000)));z=q[p:i+1];mid=.5*(z['a'].astype('f8')+z['b']);spread=z['a']-z['b'];dt=np.diff(t[max(beg,p-1):i+1]);delta=np.diff(.5*(q['a'][max(beg,p-1):i+1].astype('f8')+q['b'][max(beg,p-1):i+1]));delta[dt>2000]=0.;span=mid.max()-mid.min();first_end=np.searchsorted(t,(t[p]//1000+1)*1000)-1;first=mid[min(i,first_end)-p];scale=1+span;out.extend([(mid[-1]-first)/scale,(2*mid[-1]-mid.min()-mid.max())/scale,(mid[-1]-mid.mean())/scale,len(z)/(1+sec-t[p]//1000),np.sqrt(np.sum(delta*delta)/len(z))/100,spread.mean()/100,np.sign(delta).sum()/len(z),spread[-1]/scale]);
  v=np.array(out,'f4');err=max(err,float(np.max(np.abs(v-x[j]))));assert np.allclose(v,x[j],rtol=3e-5,atol=3e-6),(m,j,v,x[j])
 row={'month':m,'scalar_snapshots':100,'maxerr':err,'prefix':0}
 if m in (1,5,9):
  bt=np.fromfile(f'/tmp/ln36/query{m:02}.bin','i8')[:10000];cut=np.searchsorted(t,bt[-1],side='right');z=q[:min(len(q),cut+1000)].copy();bt.tofile(W/'qt.bin');np.array([],dtype='i8').tofile(W/'empty.bin');out=[]
  for flag in [0,1]:
   if flag:z['b'][cut:]+=123456;z['a'][cut:]+=123456
   z.tofile(W/'qq.bin');subprocess.run([str(W/'scan'),str(W/'qq.bin'),str(W/'qt.bin'),str(W/'empty.bin'),str(W/'qo.bin'),'/dev/null'],check=True);out.append(np.fromfile(W/'qo.bin','f4').reshape(-1,40))
  assert np.array_equal(out[0],out[1]);assert np.array_equal(out[0],np.memmap(W/f'base{m:02}.bin','f4','r',shape=(len(np.fromfile(f'/tmp/ln36/query{m:02}.bin','i8')),40))[:10000]);row['prefix']=len(bt)
 rows.append(row);print(row,flush=True)
pd.DataFrame(rows).to_csv(R/'qa_context.csv',index=False)
