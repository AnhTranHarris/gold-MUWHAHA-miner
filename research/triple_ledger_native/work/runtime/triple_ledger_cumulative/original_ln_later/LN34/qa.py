from pathlib import Path
import numpy as np,pandas as pd,json,subprocess,hashlib
P=Path(__file__).resolve().parent;W=P/'work';R=P/'results';Q=P.parent/'LN_FULL_RECONSTRUCTION';V=P.parent/'LN33_FIXED_ENTRY';DT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);AT=np.dtype([('t','<i8'),('side','<i4')]);ED=np.dtype([('t','<i8'),('f','<i8'),('x','<f4',(76,)),('y','<f4',(2,8))]);rng=np.random.default_rng(3459);rep=[]
def scalar(q,i,s):
 t0=q['t'][i];last=t0;entry=int(q['a'][i] if s==1 else q['b'][i]);sp=int(q['b'][i]-q['a'][i]);z=np.full(8,np.nan,'f4');best=worst=sp;h=0;bar=0;barp=0;H=(3000,8000,15000,30000)
 for j in range(i+1,len(q)):
  t=q['t'][j]
  if t-last>2000:return np.full(8,np.nan,'f4')
  last=t;v=int(q['b'][j])-entry if s==1 else entry-int(q['a'][j]);
  if t<=t0+30000:
   best=max(best,v);worst=min(worst,v)
   if not bar and abs(v)>=100:bar=1 if v>0 else -1;barp=v
  while h<4 and t>=t0+H[h]:z[h]=v;h+=1
  if h==4:z[4:]=[bar,barp if bar else v,best,worst];return z
 return np.full(8,np.nan,'f4')
for m in range(5,10):
 q=np.memmap(Q/f'month{m:02}.bin',DT,'r');a=np.fromfile(V/f'work/a{m:02}.bin',AT);t=np.fromfile(V/f'work/t{m:02}.bin','i8');n=6000;cut=np.searchsorted(q['t'],t[n-1],side='right');end=np.searchsorted(q['t'],t[n+1000]+31000,side='right');tp=W/'qa_t.bin';t[:n].tofile(tp);a[a['t']<=q['t'][end-1]].tofile(W/'qa_a.bin');q[:end].tofile(W/'qa_q.bin');qq=q[:end].copy();qq['b'][cut:]+=10000;qq['a'][cut:]+=10000;qq.tofile(W/'qa_q2.bin');base=np.memmap(W/f'life{m:02}.bin','f4','r',shape=(len(t),64))[:n]
 for name in ('qa_q','qa_q2'):
  subprocess.run([str(W/'lifecycle'),str(W/f'{name}.bin'),str(W/'qa_a.bin'),str(tp),str(W/'qa_x.bin'),str(W/'qa_y.bin')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);x=np.fromfile(W/'qa_x.bin','f4').reshape(-1,64);assert np.array_equal(base,x)
 # Event selection invariant: compare all timestamps <= cut, no future labels included in comparison.
 e0=np.memmap(W/f'event{m:02}.bin',ED,'r');e0=e0[e0['t']<=t[n-1]]
 for name in ('qa_q','qa_q2'):
  subprocess.run([str(W/'event_clock'),str(W/f'{name}.bin'),str(W/'qa_a.bin'),str(W/'qa_event.bin')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);e=np.fromfile(W/'qa_event.bin',ED);e=e[e['t']<=t[n-1]];assert np.array_equal(e['t'],e0['t']) and np.array_equal(e['x'],e0['x'])
 out=np.memmap(W/f'out{m:02}.bin','f4','r',shape=(len(t),2,8));ix=rng.choice(len(t),size=500,replace=False)
 for k in ix:
  i=np.searchsorted(q['t'],t[k],side='right');
  for d,s in enumerate((1,-1)):assert np.array_equal(scalar(q,i,s),out[k,d],equal_nan=True),(m,k,s)
 rep.append(dict(month=m,prefix_rows=n,event_prefix_rows=len(e0),suffix_cases=2,scalar_directional_paths=1000,exact=True));print(rep[-1],flush=True)
pd.DataFrame(rep).to_csv(R/'causality_qa.csv',index=False)
subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror',str(P.parent/'LN29/independent_grade.cpp'),'-o',str(W/'grade')],check=True);rr=[]
for f in sorted(R.glob('*.csv.gz')):
 m=int(f.stem[-6:-4]);d=pd.read_csv(f);d[['fill_time_msc','side','target_id']].to_csv(W/'qa_p.txt',sep=' ',header=False,index=False);res=subprocess.check_output([str(W/'grade'),str(Q/f'target{m:02}.txt'),str(W/'qa_p.txt')],text=True);n,c,l=map(int,res.split());assert n==len(d) and c==int((d.target_id>=0).sum());rr.append(dict(file=f.name,proposals=n,matches=c,late=l))
pd.DataFrame(rr).to_csv(R/'independent_regrade.csv',index=False);print('independent regrade',len(rr),flush=True)
for f in W.glob('qa_*'):f.unlink()
