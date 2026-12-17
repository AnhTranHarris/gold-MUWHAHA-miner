import os,sys,pathlib,ast,json,numpy as np,ctypes as C,hashlib
D=pathlib.Path(__file__).resolve().parent
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_WORK=str(D),H06_WORK=str(D),H06_RAW='/mnt/data/work_route/raw',DDEI_RAW='/mnt/data/work_route/raw')
sys.path.insert(0,str(D/'HFT09'));import run09 as M
A=M.A7;S=M.U.S7
from load_entries import load_entries,Q
def defs(p,names):
 t=ast.parse(p.read_text());nodes=[x for x in t.body if (isinstance(x,ast.FunctionDef) and x.name in names) or (isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in names for y in x.targets))];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),globals())
defs(D/'native/reference_precompute.py',{'TARGET','HORIZON','geometry','predict7'})
defs(D/'r03/fast_cache.py',{'cache_hft'})
# Use original archived *predicted* R99 schedule, not hindsight side.
for m in map(int,sys.argv[1:] or ['2']):
 q=np.memmap(f'/mnt/data/work_route/raw/month{m:02}.bin',Q,'r')[:35116];a=load_entries(m);a=a[a['fill_ordinal']<len(q)];f=np.ascontiguousarray(a['fill_ordinal'],'i4');s=np.ascontiguousarray(a['side'],'i1');assert np.array_equal(a['fill_ms'],q['t'][f]);ff=np.repeat(f,2);ss=np.tile(np.array([0,1],'i1'),len(f));z=cache_hft(q,ff,ss,m,True);assert len(z['h7off'])==len(z['j7'])+1 and np.isfinite(z['h7pred']).all() and np.isfinite(z['score9']).all();print(m,len(f),len(z['j7']),len(z['h7act']),len(z['j9']),int(z['mask9'].sum()),flush=True);np.savez_compressed(D/f'forecast_fixture_{m}.npz',f=ff,s=ss,chosen=s,**z)
