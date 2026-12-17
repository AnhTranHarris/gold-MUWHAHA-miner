"""Recompute original broad frozen R99 on the full archived offer union and pinned quotes.
No fitting or stored selected directions as input. This is not a full causal upstream replay."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,ctypes as C,hashlib,json,ast
from pathlib import Path
import numpy as np,pandas as pd
W=Path(__file__).resolve().parent; D=Path(sys.argv[1]); V=W/'original_v16'; Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
lib=C.CDLL(str(W/'v16_competition.so'));lib.unified_route.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int,C.c_void_p];lib.unified_route.restype=C.c_int
rng=np.random.default_rng(1624);env=dict(np=np,A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4'),lib=lib)
for p,names in [(V/'research.py',{'basis','statefeat'}),(V/'policy_research.py',{'uroute'})]:
 nodes=[x for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef) and x.name in names];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),env)
cal=pd.read_csv(V/'policy_calibration.csv');report=[];total=0
for m in range(1,10):
 a=dict(np.load(D/f'input{m}.npz'));n=len(a['f']);a['x']=np.memmap(D/f'x{m}.bin','f4','r').reshape(n,140);a['y']=np.memmap(D/f'y{m}.bin','i4','r').reshape(n,5);a['mask']=np.ascontiguousarray(a['mask'],'i4');p=np.ascontiguousarray(a['p'][:,1],'i1');r=cal[(cal.month==m)&(cal.schedule==1)&(cal.model=='R99_unified')].iloc[0];fb=bool(r.fallback);assert fb==(m in [1,2,3,7,8]);score=np.zeros((n,7,2),'f4')
 if not fb:
  z=np.load(V/f'policy_heads_1_{m}.npz');rt=.805011
  for s in range(2):
   b=env['basis'](a,s);ac=b@z[f'actual{s}'];vi=np.clip((b@z[f'virtual{s}'])[:,0],0,1)
   for st in range(7):
    for lo in range(0,n,20000):
     j=slice(lo,min(n,lo+20000));g=env['statefeat'](b[j],st)@z[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];score[j,st,s]=quality+.25*(np.clip(ac[j,1],0,1)-rt)+.10*np.clip(ac[j,0],-2,8)+.20*(vi[j]-.5)
  assert np.isfinite(score).all();out=env['uroute'](a,p,score,[r.buy,r.sell],1);total+=score.size
 else:out=p.copy()
 old=np.load(V/f'policy_decisions_1_{m}.npz');np.testing.assert_array_equal(a['f'],old['f']);ref=np.where(np.unpackbits(old['R99_unified_chosen'])[:n],np.unpackbits(old['R99_unified_sell'])[:n],-1).astype('i1');sel=out>=0;end=np.sort(a['t'][sel]+30000);cap=int((np.arange(sel.sum())-np.searchsorted(end,a['dt'][sel],'left')).max(initial=0));assert cap<3
 rec=dict(month=m,offers=n,fallback=fb,admitted=int(sel.sum()),reference_admitted=int((ref>=0).sum()),mismatches=int((out!=ref).sum()),admission_mismatches=int((sel!=(ref>=0)).sum()),max_prior_reservations=cap,score_sha256=None if fb else sha(score),decision_sha256=sha(out),reference_sha256=sha(ref));report.append(rec);print(rec,flush=True)
 # Store computed original admission only; never load archived sides into the router.
 np.savez_compressed(W/f'r99_route_month{m}.npz',f=a['f'],p=p,mask=a['mask'],out=out,threshold=np.array([r.buy,r.sell],'f8'),fallback=fb)
 (W/'r99_frozen_route_receipt.json').write_text(json.dumps(dict(status='PASS' if all(v['mismatches']==0 for v in report) and len(report)==9 else 'INCOMPLETE_OR_DIFFERENT',scope='Full pinned quote scanner on archived offer union, original frozen model and router. Upstream union is archived; no fit or live authority.',score_coordinates=total,months=report),indent=2)+'\n')
