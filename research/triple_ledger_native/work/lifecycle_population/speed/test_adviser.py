"""Original-source bitwise parity and timed repeated-solve benchmark."""
from pathlib import Path
import ast, numpy as np,time,json
from adviser_exact import residual_surface
source=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative/original_r99/run.py'
tree=ast.parse(source.read_text());f=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='residual')
g={'np':np};exec(compile(ast.Module(body=[f],type_ignores=[]),str(source),'exec'),g)
old=g['residual'];rng=np.random.default_rng(55);out=[]
for n in (0,4,16,32,64,128,256):
    d=318;z=rng.normal(size=(n,d)).astype('f4');w=rng.normal(size=(d,4)).astype('f4');x=rng.normal(size=(7,d)).astype('f4');y=rng.normal(size=(n,4)).astype('f4');r=np.arange(n);B=rng.normal(size=(d,d));G=B.T@B+180*np.eye(d);inv=np.linalg.inv(G)
    ref=lambda:np.stack([old(z,w,xx,r,y,inv) for xx in x])
    new=lambda:residual_surface(z,w,x,r,y,inv)
    a,b=ref(),new();assert a.tobytes()==b.tobytes(),n
    repeats=20 if n<128 else 5
    def timing(fn):
        t=time.perf_counter()
        for _ in range(repeats):fn()
        return (time.perf_counter()-t)/repeats
    p,q=timing(ref),timing(new)
    out.append(dict(rows=n,original_ms=p*1000,optimized_ms=q*1000,speedup=p/q,bitwise_equal=True))
print(json.dumps(out,indent=2))
