"""Frozen source-body comparison and prefix/teacher construction tests; never calls fit."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ast,types,json,subprocess,copy
from pathlib import Path
import numpy as np
from v16_source import OriginalV16,RATE
W=Path(__file__).resolve().parent;os.chdir(W);v=OriginalV16();q=np.fromfile('quotes.bin',dtype=[('t','i8'),('b','i4'),('a','i4')]);a=dict(np.load('v16_archive_union_fixture.npz'));subprocess.run(['./v16_scan_original','quotes.bin','v16_fixture_f.bin','v16_expected.x','v16_expected.y',str(len(q))],check=True);a['x']=np.fromfile('v16_expected.x','f4').reshape(-1,140);a['y']=np.fromfile('v16_expected.y','i4').reshape(-1,5)
# Original inference functions with only training/writing statements removed and archived frozen heads loaded in their place.
def frozen_func(file,name):
 node=next(x for x in ast.parse((W/'original_v16'/file).read_text()).body if isinstance(x,ast.FunctionDef) and x.name==name);loop=next(x for x in node.body if isinstance(x,ast.For));lo=[]
 for st in loop.body:
  z=ast.unparse(st)
  if z.startswith(('h =','hist =','cat =','X, Y =','assert len(X)','models.update','heads.update','target =','tree_models[')) or z.startswith('tree.fit('):continue
  if z.startswith('W = fit'):st=ast.parse("W = H[f'corr{s}']").body[0]
  if z.startswith('D = fit'):st=ast.parse("D = H[f'direct{s}']").body[0]
  if z.startswith('A0 = fit'):st=ast.parse("A0 = H[f'actual{s}']").body[0]
  if z.startswith('V = fit'):st=ast.parse("V = H[f'virtual{s}']").body[0]
  if z.startswith('tree = LGBM'):st=ast.parse("tree = types.SimpleNamespace(booster_=trees[mode,m,s])").body[0]
  # LightGBM cannot predict an empty matrix. Empty side-admission populations are valid here.
  if isinstance(st,ast.For) and name=='prediction':
   for i,child in enumerate(st.body):
    if 'tree.booster_.predict' in ast.unparse(child):st.body[i]=ast.parse('if len(j):\n '+ast.unparse(child)).body[0]
  lo.append(st)
 loop.body=lo;node.body=[*node.body[:node.body.index(loop)+1],node.body[-1]];scope=dict(np=np,types=types,RATE=RATE,basis=v.r['basis'],statefeat=v.r['statefeat'],trees=v.trees);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),file,'exec'),scope);return scope[name]
ref=frozen_func('research.py','prediction');refp=frozen_func('policy_research.py','predict');coords=routes=branchchecks=prefixchecks=0;fitting={};results=[]
for m in range(1,10):
 Z=v.static(m,a['x'],a['mask'],a['p']);O=v.batch(m,a,Z);n=len(Z)
 for mode in range(2):
  if m>1:
   c,s=ref(a,v.H[mode,m],mode,m);p=refp(a,v.J[mode,m],mode,m);z=Z[:,618+86*mode:704+86*mode];np.testing.assert_allclose(z[:,:2],c,rtol=3e-6,atol=3e-6);np.testing.assert_allclose(z[:,2:58],s.transpose(1,0,2,3).reshape(n,-1),rtol=3e-6,atol=3e-6);np.testing.assert_allclose(z[:,58:],p.transpose(1,0,2,3).reshape(n,-1),rtol=3e-6,atol=3e-6);coords+=86*n
  T=v.branch(m,a,Z,mode);assert np.array_equal(T[:,-1],O[:,mode*16+9]);branchchecks+=len(T)*11
  hist=v.r['history'](a,a['p'][:,mode].copy(),O[:,mode*16+5].astype('i1'),m,mode);record=v.s['record'](a,a['p'][:,mode].copy(),T[:,5:9].astype('f4'),T[:,9].astype('i4'),T[:,10].astype('i1'),m,mode);assert len(hist)==len(record)==2
  for s in range(2):
   h=hist[s];r=record[s];assert len(h)==8 and len(r)==6;assert [x.shape[1] for x in h]==[239,2,318,4,239,2,239,1];assert [x.shape[1] for x in r]==[318,4,239,2,239,1];assert all(np.isfinite(x).all() for x in (*h,*r));fitting[f'{m}/{mode}/{s}']=[len(h[k]) for k in (0,2,4,6)]+[len(r[k]) for k in (0,2,4)]
 for j in (1,17,90,n):
  sub={k:z[:j] for k,z in a.items() if isinstance(z,np.ndarray) and len(z)==n};S=v.static(m,sub['x'],sub['mask'],sub['p']);np.testing.assert_allclose(S,Z[:j],rtol=1e-5,atol=2e-5);np.testing.assert_array_equal(v.batch(m,sub,S),O[:j]);prefixchecks+=j*(790+32)
 routes+=O.size;results.append(dict(month=m,admitted=[int((O[:,i]>=0).sum()) for i in range(32)],nonfallback=[int((~v.fb[mode,m]).sum()) for mode in range(2)]));print('month',m,'passed',flush=True)
out=dict(status='PASS',frozen_head_comparisons=coords,router_outputs=routes,branch_coordinates=branchchecks,prefix_coordinates=prefixchecks,fitting_input_counts=fitting,fixtures=results,fit_called=False,scope='January recorded geometry and source masks reused with original nine calendar-model sets; not later-month market replay. Original fitting-input construction functions invoked, no training.')
Path('v16_frozen_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if k not in ('fixtures','fitting_input_counts')})
