"""Original V5 callback and causal transport inputs, with receipt capture only."""
import os,sys,ast,pathlib,types,ctypes as C
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent
os.environ['HYBRIDGATE_COMPACT']='1';sys.path.insert(0,str(D/'protected_transport'))
import study as T,transport as V
sys.path.pop(0)
def make(month,a,callback,note):
    models={};cols=np.array(V.VIEWS['transport']);support_rows=0;max_maturity=None
    if month>=3:
        cut=int(pd.Timestamp(f'2026-{month:02}-01',tz='UTC').timestamp()*1000)
        support=pd.concat([T.load(T.A/f'enriched_{k:02}.csv') for k in range(2,min(month,6))]+[T.load(T.A/'stress_enriched.csv')],ignore_index=True)
        support=support[support.maturity<cut];assert len(support) and support.maturity.max()<cut
        support_rows=len(support);max_maturity=int(support.maturity.max())
        for act in (1,2):
            for sd in (0,1):
                tr=support[(support.act==act)&(support.x0==sd)]
                if len(tr)>=16:models[act,sd]=V.Transport(tr,'transport')
    src=D/'run_r03_v5.py';tree=ast.parse(src.read_text());run=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='run');fn=next(x for x in run.body if isinstance(x,ast.FunctionDef) and x.name=='cbfn')
    tr=next(x for x in fn.body if isinstance(x,ast.Try));idx=next(i for i,x in enumerate(tr.body) if isinstance(x,ast.Expr) and ast.unparse(x).startswith('V.lib.transport('));tr.body.insert(idx+1,ast.parse('note(v)').body[0]);ast.fix_missing_locations(fn)
    counts=[0,0,0];errors=[];env=dict(np=np,m=month,r=types.SimpleNamespace(original_callback=callback),a=a,transport_on=True,models=models,cols=cols,counts=counts,errors=errors,V=V,T=T,note=note)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(src),'exec'),env)
    return env['cbfn'],counts,errors,dict(support_rows=support_rows,max_maturity=max_maturity,models=len(models))
