from develop import *
import subprocess
S=np.dtype([('t','<i8'),('side','<i4'),('score','<f4')]);D=np.dtype([('t','<i8'),('ord','<i8'),('fill','<i8'),('side','<i4'),('score','<f4'),('kind','<i4')]);rng=np.random.default_rng(3737);rr=[]
for m in [1,5,9]:
 s=np.memmap(W/f'signal{m:02}.bin',S,'r');q=np.memmap(U/f'month{m:02}.bin',Q,'r');cut=int(s['t'][9999]);end=np.searchsorted(q['t'],cut+3000,side='right');sub=q[:end].copy();s[:10000].tofile(W/'test_signals.bin');sub.tofile(W/'test_q.bin');sub['b'][sub['t']>cut]+=100000;sub['a'][sub['t']>cut]+=100000;sub.tofile(W/'test_shock_q.bin');vv=[]
 for n in ['test_q','test_shock_q']:
  subprocess.run([str(W/'follow_scan'),str(W/f'{n}.bin'),str(W/'test_signals.bin'),str(W/f'{n}_out.bin')],check=True);v=np.fromfile(W/f'{n}_out.bin',D);vv.append(v[v['t']<=cut])
 assert np.array_equal(vv[0],vv[1]);actual=np.fromfile(W/'test_q_out.bin',D);ix=rng.choice(10000,1000,replace=False);want=[]
 # independent vector search of first simultaneous direction/failure crossing
 for v in s[ix]:
  j=np.searchsorted(q['t'],v['t'],side='right')-1;k=np.searchsorted(q['t'],v['t']+1250,side='right');p=q[j+1:k];b=v['side']*(p['b']-q[j]['b']);a=v['side']*(p['a']-q[j]['a']);ok=(np.minimum(a,b)>=5)|(np.maximum(a,b)<=-8);hits=np.flatnonzero(ok)
  if len(hits):
   h=hits[0]+j+1;e=1 if min(b[h-j-1],a[h-j-1])>=5 else -1;want.append((int(q[h]['t']),h+1,int(q[h+1]['t']),int(v['side'])*e,float(v['score']),e))
 # every expected scalar event appears in sorted stream; no duplicates assumed
 aset=set(map(tuple,actual.tolist()));assert all(x in aset for x in want);rr.append(dict(month=m,prefix_events=len(vv[0]),scalar_sample=len(ix),scalar_resolved=len(want)))
pd.DataFrame(rr).to_csv(R/'follow_qa.csv',index=False);print(rr)
