import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='2'
import ast,ctypes as C,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np,pandas as pd
from scipy.linalg import solve
P=Path(sys.argv[1]).resolve();V=P/'original_v16';D=Path(sys.argv[2]).resolve();R=Path(sys.argv[3]).resolve();D.mkdir(parents=True,exist_ok=True);subprocess.run(['g++','-O3','-std=c++17',str(V/'scan.cpp'),'-o',str(D/'scan')],check=True);subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(V/'competition.cpp'),'-o',str(D/'competition.so')],check=True);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
lib=C.CDLL(str(D/'competition.so'));lib.policy_counter.argtypes=[C.c_int]+[C.c_void_p]*10;lib.policy_counter.restype=None
rng=np.random.default_rng(1624);env=dict(np=np,pd=pd,O=V,lib=lib,RATE=[.8413,.805011],A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4'))
for file,ns in [('research.py',{'basis','statefeat','sample'}),('policy_research.py',{'first_policy','record'})]:
 nodes=[n for n in ast.parse((V/file).read_text()).body if isinstance(n,ast.FunctionDef) and n.name in ns];assert {n.name for n in nodes}==ns;exec(compile(ast.Module(body=nodes,type_ignores=[]),file,'exec'),env)
u=np.load(P/'v16_archive_union_all_months.npz');pins={Path(f).name:h for h,f in (l.split() for l in (V/'RAW_QUOTES.sha256').read_text().splitlines())}; histories={0:[],1:[]};out=[];archived=pd.read_csv(V/'policy_receipt.csv'); training_end={};bankdir=D/'qualified';bankdir.mkdir(exist_ok=True)
for m in range(1,10):
 p=R/f'month{m:02}.bin';assert sha(p)==pins[p.name];q=np.memmap(p,Q,'r');f=np.ascontiguousarray(u[f'f{m}'],'i4');n=len(f);a=dict(f=f,mask=np.ascontiguousarray(u[f'mask{m}'],'i4'),p=np.ascontiguousarray(u[f'p{m}'],'i1'),dt=np.ascontiguousarray(q['t'][f-1]),t=np.ascontiguousarray(q['t'][f]));f.tofile(D/f'f{m}.bin');subprocess.run([str(D/'scan'),str(p),str(D/f'f{m}.bin'),str(D/f'x{m}.bin'),str(D/f'y{m}.bin'),'0'],check=True);a['x']=np.memmap(D/f'x{m}.bin','f4','r').reshape(n,140);a['y']=np.memmap(D/f'y{m}.bin','i4','r').reshape(n,5)
 for mode in [int(sys.argv[4])]:
  parent=a['p'][:,mode].copy(); H=histories[mode]
  co,st,chosen,score,th=env['first_policy'](a,parent,mode,m);hist=env['record'](a,parent,co,st,chosen,m,mode)
  report=dict(month=m,mode=mode,chosen=int((chosen>=0).sum()),state=int(((st>=0)&(a['t']-a['dt']<=2000)).sum()),cost_nonzero=int((co[:,0]!=0).sum()),cost_mean=float(co[(st>=0)&(a['t']-a['dt']<=2000),0].mean()),samples=[[len(h[k]) for k in (0,2,4)] for h in hist]);ref=archived[(archived.month==m)&(archived.schedule==mode)].iloc[0];assert report['chosen']==ref.policy_chosen and report['state']==ref.available and report['cost_nonzero']==ref.cost_nonzero and np.isclose(report['cost_mean'],ref.cost_mean_cents,rtol=1e-8,atol=1e-8);report.update(quotes=len(q),offer_count=n,quote_sha256=sha(p),archived_parent_and_counter_receipt_match=True);print('record',report,flush=True)
  if H:
   bank=V/f'policy_heads_{mode}_{m}.npz';z=np.load(bank);errs={}; gs={}; counts={};inv_errors={}; qualified={}
   for s in (0,1):
    for name,k,reg in [('direct',0,180),('actual',2,220),('virtual',4,220)]:
     X=np.concatenate([h[s][k] for h in H]);Y=np.concatenate([h[s][k+1] for h in H]);W=z[name+str(s)];G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1;rhs=(X.T@Y).astype('f8');res=rhs-G@W.astype('f8');err=float(np.abs(solve(G,res,assume_a='pos')).max());key=name+str(s);errs[key]=err;counts[key]=len(X);qualified[key]=bool(err<2e-4);
     if qualified[key]:
      inv=solve(G,np.eye(len(G)),assume_a='pos');inv_errors[key]=float(np.max(np.abs(G@inv-np.eye(len(G)))));assert inv_errors[key]<1e-8;gs[key]=inv
   report.update(frozen_coefficient_residual=errs,qualified=qualified,sample_counts=counts,inverse_identity_errors=inv_errors,head_sha256=sha(bank),training_months=list(range(max(1,m-3),m)),training_end_ms=training_end[m-1],first_quote_ms=int(q['t'][0]));assert report['training_end_ms']<report['first_quote_ms'];
   if gs:
    gp=bankdir/f'geometry_r99_{mode}_{m}.npz';np.savez_compressed(gp,**gs);report['geometry_sha256']=sha(gp)
   print('prior',m,errs,flush=True)
  training_end[m]=int(q['t'][-1]);H.append(hist);H[:]=H[-3:];out.append(report);(D/f'r99_gram_receipt_{mode}.json').write_text(json.dumps(dict(scope='Original frozen V16 policy_counter/record historical normal equations; prior inverse only, no model fit or coefficient replacement; source union archived',status='COMPLETE' if m==9 else 'PARTIAL',fit_executed=False,update_executed=False,authority_changed=False,months=out),indent=2))
