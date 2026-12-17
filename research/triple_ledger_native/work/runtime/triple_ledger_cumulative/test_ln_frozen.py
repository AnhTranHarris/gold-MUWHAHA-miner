"""Compare the original native flat-tree scores with each preserved LightGBM model.
Use the exact scanner outputs from verify_ln. No fitting."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from pathlib import Path
import json,ast
import numpy as np,lightgbm as lgb
W=Path(__file__).resolve().parent;src=W/'original_ln/original/LN15_LN16';r1=W/'original_ln/original/LN04_LN12_R1/trained';dt=lambda n:np.dtype([('t','i8'),('fill','i8'),('x','f4',(n,)),('p','f4',(8,))]);a=np.fromfile(W/'ln15_score.bin',dt(320));b=np.fromfile(W/'ln16_score.bin',dt(416));assert len(a)>0 and len(a)==len(b)
def defs(p,names,env):
 t=ast.parse(p.read_text());nodes=[n for n in t.body if (isinstance(n,ast.FunctionDef) and n.name in names) or (isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id in names for k in n.targets))];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),env);return env
x=defs(src/'fit.py',{'cols_for','cols'},{'np':np});z=defs(src/'grid_fit.py',{'cols'},{'np':np}) if False else None
# grid_fit.py uses a compound semicolon statement for the original columns.
z=defs(src/'grid_fit.py',{'cols'},{'np':np});results=[]
for name,c,idx in zip(('direct','arrival','direction','formation','barrier'),x['cols'],([0,1],[2],[3],[4],[5,6])):
 p=lgb.Booster(model_file=str(src/(name+'.lgb'))).predict(a['x'][:,c],num_threads=1);p=p[:,1:] if p.ndim==2 else p[:,None];want=a['p'][:,idx];np.testing.assert_allclose(p,want,atol=2e-7,rtol=2e-7);results.append(dict(name=name,rows=len(p),coordinates=p.size,max_error=float(np.max(abs(p-want)))))
for k,(name,c) in enumerate(zip(('rolling_control','fib_grid','lattice','lattice_only'),z['cols'])):
 p=lgb.Booster(model_file=str(src/(name+'.lgb'))).predict(b['x'][:,c],num_threads=1)[:,1:];want=b['p'][:,2*k:2*k+2];np.testing.assert_allclose(p,want,atol=2e-7,rtol=2e-7);results.append(dict(name=name,rows=len(p),coordinates=p.size,max_error=float(np.max(abs(p-want)))))
r=np.fromfile(W/'ln_r1_probe.bin',np.dtype([('t','i8'),('fill','i8'),('s','f4',(360,)),('g','f4',(112,))]));assert len(r)==len(a)
# Native LN04/LN12 tree probabilities compared independently in verify_ln.
# Original nonlinear fusion fixture: immutable OOF-derived coefficients only.
e=defs(src/'grade.py',{'neural'},{'np':np,'P':src});
for k in ('specialists','hybrid'):
 f=np.load(src/(k+'_fixture.npz'));p=e['neural'](f['p'],k);np.testing.assert_allclose(p,f['q'],atol=2e-6,rtol=2e-6);results.append(dict(name=k,rows=len(p),coordinates=p.size,max_error=float(np.max(abs(p-f['q'])))))
(W/'ln_frozen_receipt.json').write_text(json.dumps(dict(status='PASS',results=results,fit_called=False),indent=2)+'\n');print(results)
