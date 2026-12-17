"""Original 4B competing-renewal/decay hazard source; frozen reproduction only."""
import ast,ctypes as C,json,tempfile,shutil,inspect
from pathlib import Path
from types import SimpleNamespace
import numpy as np,pandas as pd
from h06r4c_pretraining import W,H,O,H06R4CSource,lib as grid,scan as grid_scan,gaps,sha,ptr,ro,immutable_npz,original_defs
D=W/'original_h06r_cycle4b';RAW=W.parent/'tl_range05_scratch/raw';S=64;A=6;NA=-1000000000;INF=2147483647;P=C.c_void_p
lib=C.CDLL(str(W/'h06r4b_original_hazard.so'));lib.hazards.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P,P,P];lib.hazards.restype=None
a=SimpleNamespace(basis=O['basis'],score=O['score']);h=SimpleNamespace(grade=H['grade'],sha=sha)
B=original_defs(D/'run.py',('fit','predict','policy','memory'),(),dict(np=np,a=a,S=S,A=A,NA=NA,INF=INF))
def scan(q,f,s,r,*,grid_data=None):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');r=np.ascontiguousarray(r,'i4');n=len(f)
 if grid_data is None:
  e=grid.make(ptr(q),len(q));assert e
  try:grid_data=grid_scan(e,f,s,r)
  finally:grid.destroy(e)
 x,o,g,v,_=grid_data;types=np.full((n,S,A),3,'i1');cash=np.full((n,S,A),NA,'i4');req=np.full((n,S,A),-1,'i4');mark=np.full((n,S),NA,'i4');lib.hazards(ptr(q),len(q),ptr(f),ptr(s),ptr(o),n,ptr(types),ptr(cash),ptr(req),ptr(mark));return x,o,g,v[:,:,0],types,cash,req,mark

def get(m):
 src=H06R4CSource(RAW/f'month{m:02}.bin',m);idx,f,s,r=src.sample('R99 broad');q=src.q;gap=gaps(q);return q,gap,f,s,r,scan(q,f,s,r)

def fit_argument_checks(d,mask,rv,rk):
 x,o,g,im,ty,ca,rr,mk=d;count=0
 for mode in ('cost','reanchor'):
  inspect.signature(B['fit']).bind(d,mask,rv,rk,mode)
  for k in range(6):
   i,j=np.where(mask[:,None]&(g==k)&(im!=NA));i,j=i[::2],j[::2];z=a.basis(x[i,j],'uniform' if mode=='cost' else 'joint');good=rk[i];y=np.clip(im[i[good],j[good]]-rv[i[good]],-2000,2000).astype('f4');assert len(z[good])==len(y);assert np.isfinite(z).all();count+=1
   for b in range(A):
    t=ty[i,j,b];ok=ca[i,j,b]!=NA;delta=np.where(ok,np.clip(ca[i,j,b]-im[i,j],-2000,2000),0).astype('f4');target=np.column_stack([np.eye(4,dtype='f4')[t],delta]);assert target.shape==(len(z),5) and np.isfinite(target).all();count+=1
 return count

def verify_month(m):
 frozen=immutable_npz(D/f'models_{m}.npz');fit_groups=0
 # Execute the exact original body except the fit assignment: inject immutable
 # archived coefficients at that single source location. Never call fit().
 tree=ast.parse((D/'run.py').read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
 class Freeze(ast.NodeTransformer):
  count=0
  def visit_Assign(self,node):
   if isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name) and node.value.func.id=='fit':
    self.count+=1;node.value=ast.copy_location(ast.Subscript(value=ast.Name(id='frozen',ctx=ast.Load()),slice=ast.Name(id='mode',ctx=ast.Load()),ctx=ast.Load()),node.value)
   return self.generic_visit(node)
 fr=Freeze();main=fr.visit(main);assert fr.count==1;ast.fix_missing_locations(main)
 with tempfile.TemporaryDirectory(prefix='4b_source_') as tmp:
  out=Path(tmp)
  if m>2:shutil.copyfile(D/f'memory_{m-2}.npy',out/f'memory_{m-2}.npy')
  def load(month):
   nonlocal fit_groups
   q,gap,f,s,r,d=get(month)
   if month==m-1:
    days=q['t'][f]//86400000;split=np.unique(days)[int(len(np.unique(days))*.65)]*86400000;rv,rk,_=H['grade'](q,gap,f,s,r);fit_groups=fit_argument_checks(d,q['t'][f]+30000<split,rv,rk)
   return q,gap,f,s,r,d
  def blocked(*args):raise AssertionError('unexpected fitting attempt')
  env=dict(B, np=np,pd=pd,json=json,D=out,h=h,a=a,get=load,frozen=frozen,fit=blocked);exec(compile(ast.Module(body=[main],type_ignores=[]),str(D/'run.py'),'exec'),env);env['main'](m)
  for n in ('score','cal','prob'):
   old=D/f'{n}_{m}.csv';new=out/old.name
   if old.stat().st_size<=1:assert new.read_bytes()==old.read_bytes()
   else:pd.testing.assert_frame_equal(pd.read_csv(new),pd.read_csv(old),check_dtype=False)
  for n in ('models','decisions'):
   old=immutable_npz(D/f'{n}_{m}.npz');new=immutable_npz(out/f'{n}_{m}.npz');assert set(new)==set(old)
   for k in new:np.testing.assert_array_equal(new[k],old[k])
  np.testing.assert_array_equal(np.load(out/f'memory_{m}.npy'),np.load(D/f'memory_{m}.npy'));assert json.loads((out/f'gates_{m}.json').read_text())==json.loads((D/f'gates_{m}.json').read_text())
  old=json.loads((D/f'complete_{m}.json').read_text());new=json.loads((out/f'complete_{m}.json').read_text());assert old['cash_checks']==new['cash_checks'];return dict(month=m,paths=len(immutable_npz(out/f'decisions_{m}.npz')['reference']),cash_checks=new['cash_checks'],fit_argument_groups=fit_groups,request_coordinates=sum(v.size for v in immutable_npz(out/f'decisions_{m}.npz').values()),calibration_rows=0 if m==1 else len(pd.read_csv(out/f'cal_{m}.csv')),memory_coordinates=int(np.load(out/f'memory_{m}.npy').size),fit_called=False)
