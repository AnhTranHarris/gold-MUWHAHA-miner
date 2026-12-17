from develop import *
import subprocess,hashlib
rng=np.random.default_rng(3707);rr=[];a,f,i,z=data(5);ix=rng.choice(len(a),4000,replace=False);x=xmat(a,f,i,ix);x.tofile(W/'qa_x.bin')
for p in sorted(R.glob('*.txt')):
 md=lgb.Booster(model_file=str(p));out=np.frombuffer(subprocess.check_output([str(U/'portable'),str(R/'portable'/f'{p.stem}.forest'),str(W/'qa_x.bin')]),'f8');err=float(np.max(abs(out-md.predict(x,num_threads=4))));assert err<1e-8;rr.append(dict(model=p.stem,rows=len(x),maxerror=err))
pd.DataFrame(rr).to_csv(R/'portable_qa.csv',index=False)
rr=[]
for m in [1,5,9]:
 a,f,i,z=data(m);cut=int(a['t'][9999]);q=np.memmap(U/f'month{m:02}.bin',Q,'r');end=np.searchsorted(q['t'],cut+35000,side='right');sub=q[:end].copy();sub.tofile(W/'qa_q.bin');sub['b'][sub['t']>cut]+=100000;sub['a'][sub['t']>cut]+=100000;sub.tofile(W/'qa_shock_q.bin');v=[]
 for name in ['qa_q','qa_shock_q']:
  subprocess.run([str(W/'scan'),str(W/f'{name}.bin'),f'/tmp/ln36/query{m:02}.bin',str(W/f'{name}_out.bin'),str(cut)],check=True);v.append(np.fromfile(W/f'{name}_out.bin','f4').reshape(-1,36))
 assert np.array_equal(v[0],v[1]) and np.array_equal(v[0],i[:len(v[0])]);rr.append(dict(month=m,rows=len(v[0]),exact=True))
pd.DataFrame(rr).to_csv(R/'prefix_qa.csv',index=False)
