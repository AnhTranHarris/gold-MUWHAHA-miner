"""Recover original frozen R99 Gram assets from pinned quote and archived source populations.
No new fitted head is saved. The original normal() coefficient solve is a witness against the immutable head.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
import ast,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
from scipy.linalg import solve
from numpy.lib.format import open_memmap
P=Path(__file__).resolve().parent; D=Path(sys.argv[1]).resolve(); V=P/'original_v16'; R=D/'raw'; O=D/'gram';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def defs(path,names,env,replace=None):
 text=path.read_text();text=text.replace('/tmp/aovl16',str(D)) if replace else text
 nodes=[x for x in ast.parse(text).body if isinstance(x,ast.FunctionDef) and x.name in names];assert {n.name for n in nodes}==set(names);exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env);return env
rng=np.random.default_rng(1624);r99=defs(V/'research.py',{'basis','sample'},dict(np=np,A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4')))
source=P/'original_r99/training_geometry.py';env=defs(source,{'normal','r99_hist'},dict(np=np,solve=solve,V16=V,r99=r99),True)
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);u=np.load(P/'v16_archive_union_all_months.npz');months={};history={}
for line in (V/'RAW_QUOTES.sha256').read_text().splitlines():
 h,f=line.split();m=int(Path(f).stem[-2:]);p=R/Path(f).name;assert sha(p)==h; q=np.memmap(p,Q,'r');f=np.ascontiguousarray(u[f'f{m}'],'i4');mask=u[f'mask{m}'];parents=u[f'p{m}'];assert np.all(np.diff(f)>0) and f[0]>0 and f[-1]<len(q)
 with np.load(V/f'decisions_1_{m}.npz') as z:np.testing.assert_array_equal(f,z['f'])
 np.savez(D/f'input{m}.npz',f=f,mask=mask,p=parents,dt=q['t'][f-1],t=q['t'][f]);f.tofile(D/f'f{m}.bin');subprocess.run([str(D/'scan99'),str(p),str(D/f'f{m}.bin'),str(D/f'x{m}.bin'),str(D/f'y{m}.bin'),'0'],check=True)
 months[m]={'quotes':len(q),'quote_sha256':h,'source_union':len(f),'first_ms':int(q['t'][0]),'last_ms':int(q['t'][-1]),'x_sha256':sha(D/f'x{m}.bin'),'y_sha256':sha(D/f'y{m}.bin')};print('source month',m,months[m],flush=True)
 # The original broad-schedule training recipe and RNG; no alternative populations.
 if m<9:
  hist=env['r99_hist'](m);history[m]=hist
  print('history month',m,[(len(h[0]),len(h[2])) for h in hist],flush=True)
 if m>1:
  prior=list(range(max(1,m-3),m));a={};diff={};samples={};wpath=V/f'policy_heads_1_{m}.npz'
  with np.load(wpath) as z:
   for s in (0,1):
    for name,k in [('actual',0),('virtual',2)]:
     X=np.concatenate([history[j][s][k] for j in prior]);Y=np.concatenate([history[j][s][k+1] for j in prior]);key=f'{name}{s}';samples[key]=len(X)
     try:a[key],diff[key]=env['normal'](X,Y,220,z[key])
     except AssertionError as exc:diff[key]=str(exc);print('REJECTED',m,key,exc,flush=True)
     del X,Y
  out=O/f'geometry_r99_{m}.npz';qualified=len(a)==4
  if qualified:np.savez_compressed(out,**a)
  months[m]['prior']={'qualified':qualified,'training_months':prior,'head_sha256':sha(wpath),'geometry_sha256':sha(out) if qualified else None,'sample_counts':samples,'max_coefficient_error':diff,'training_end_ms':months[m-1]['last_ms']};print('R99 historical Gram',m,months[m]['prior'],flush=True)
  for old in list(history):
   if old<m-2:del history[old]
 (O/'r99_prior_receipt.json').write_text(json.dumps(dict(status='COMPLETE_ATTEMPT' if m==9 else 'PARTIAL',months=months,source_sha256=sha(source),scope='Original broad schedule R99 historical Gram reconstruction; original normal() solves solely as coefficient-parity witness; no new head saved, no authority'),indent=2)+'\n')
