"""Original R32–R35 source inference and native received-prefix routing; no fit."""
import ast
from pathlib import Path
import numpy as np,pandas as pd
from numba import njit
ROW=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
assert ROW.itemsize==112
# Keep original function bodies; cache flag only disabled for dynamically loaded source.
def load(path,names,scope=None):
 scope=dict(np=np,njit=njit,**(scope or {})); nodes=[n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in names];assert {n.name for n in nodes}==set(names)
 for n in nodes:
  for d in n.decorator_list:
   if isinstance(d,ast.Call):
    for k in d.keywords:
     if k.arg=='cache':k.value=ast.Constant(False)
 exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),'exec'),scope);return scope
class OriginalV9:
 def __init__(self,root):
  root=Path(root);self.r=load(root/'research.py',{'transform','predictions','relscore','route','calc'});self.a=load(root/'adaptive.py',{'allocate'});self.W={};self.th={}
  for mode in range(2):
   c=pd.read_csv(root/f'calibration_{mode}.csv');a=pd.read_csv(root/f'adaptive_calibration_{mode}.csv')
   for m in range(1,10):
    self.W[mode,m]=np.load(root/f'coeff_{mode}_{m}.npz')['coef'];self.th[mode,m]=np.r_[c[c.month==m].threshold.to_numpy(),a[a.month==m].threshold.to_numpy()];assert self.W[mode,m].shape==(419,20) and self.th[mode,m].shape==(9,)
  # Original R35 prep scoring expressions, no file/cache dependencies.
  node=next(n for n in ast.parse((root/'adaptive.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='prep')
  stmts=[n for n in node.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('surv','pred','q','score')]
  assert len(stmts)==4
  scope={'np':np};exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.FunctionDef(name='scores',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=k) for k in ('a','s','p')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=stmts+[ast.Return(ast.Tuple([ast.Name(id='score',ctx=ast.Load()),ast.Name(id='pred',ctx=ast.Load())],ctx=ast.Load()))],decorator_list=[])],type_ignores=[])),str(root/'adaptive.py'),'exec'),scope);self.score35=scope['scores']
 def static(self,m,x,geo):
  out=[]
  for mode in range(2):
   z=self.r['transform'](x[:,211*mode:211*mode+187].astype('f4'),geo.astype('f4'));raw=z@self.W[mode,m];out.append(np.column_stack((z,raw)))
  return np.column_stack((geo,*out)) # 942 =64+2*439
 def policy(self,m,rows,parent,static,paths):
  out=[]
  for mode in range(2):
   b=parent[:,mode].astype('i4');s=np.where(b>=0,b,rows['sel'] if mode==0 else rows['base_side']).astype('i4') # caller sets shadow side fields to exact original parent sign
   raw=static[:,20*mode:20*(mode+1)] if static.shape[1]==40 else static[:,64+mode*439+419:64+(mode+1)*439];pred,prob=self.r['predictions'](rows,s,raw,np.eye(20),mode);score35,p35=self.score35(rows,s,raw.reshape(-1,2,10));th=self.th[mode,m];res=[]
   for k,(sc,sd) in enumerate(pred):
    chosen=b if m==1 else self.r['calc'](rows,sc,sd,th[k],prob,k if k in (3,5) else 0);res.append(chosen[-1])
   for typ in (0,1):
    chosen=b if m==1 else self.a['allocate'](rows['dt'].copy(),rows['t'].copy(),score35,s,th[7+typ],rows['group'].copy(),rows['y'].copy(),rows['valid'].copy(),paths,p35,typ);res.append(chosen[-1])
   out.extend([*[sc[-1] for sc,sd in pred],*[sd[-1] for sc,sd in pred],*p35[-1].ravel(),score35[-1],*np.nan_to_num(th,nan=0.),*res])
  return np.array(out,'f8') # 78 =2*39
