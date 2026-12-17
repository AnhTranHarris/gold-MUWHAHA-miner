"""Source-exact original normal-equation comparison under an explicitly named BLAS kernel."""
import os,sys,ast
import numpy as np
from scipy.linalg import solve
from pathlib import Path
D=Path(__file__).resolve().parent;V=D.parent/'work_observed/original_v16';src=D/'original_route/training_geometry.py';rng=np.random.default_rng(1624);e=dict(np=np,A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4'));n={'basis','sample'};exec(compile(ast.Module(body=[x for x in ast.parse((V/'research.py').read_text()).body if isinstance(x,ast.FunctionDef) and x.name in n],type_ignores=[]),'r','exec'),e);v=dict(np=np,solve=solve,V16=V,r99=e);exec(compile(ast.Module(body=[x for x in ast.parse(src.read_text().replace('/tmp/aovl16',str(D))).body if isinstance(x,ast.FunctionDef) and x.name in ('r99_hist','normal')],type_ignores=[]),'h','exec'),v)
m=int(sys.argv[1]);H=[v['r99_hist'](j) for j in range(max(1,m-3),m)];z=np.load(V/f'policy_heads_1_{m}.npz');out={}
for s in [0,1]:
 for name,k in [('actual',0),('virtual',2)]:
  X=np.concatenate([h[s][k] for h in H]);Y=np.concatenate([h[s][k+1] for h in H]);W=z[name+str(s)];G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=220;G[0,0]-=219;w=solve(G,(X.T@Y).astype('f8'),assume_a='pos').astype('f4');out[name+str(s)]=float(np.max(abs(w-W)))
print(os.environ.get('OPENBLAS_CORETYPE'),m,out,flush=True)
