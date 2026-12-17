"""Frozen V10 R36–R44 inference; exact archived formulas and native route10. No fitting."""
import ast,ctypes as C
from pathlib import Path
import numpy as np,pandas as pd,lightgbm as lgb
from numba import njit
from v9_source import load,ROW
NAMES=['R36_tail','R36_cash','R37_capacity','R38_location','R39_joint','R39_adaptive','R39_capacity_location','R39_matched','R39_broad'];TYPES=[0,1,2,3,4,5,6,7,5]
EX=['R40_coverage','R40_joint','R41_pairrank','R42_coop','R42_broad'];ET=[0,4,0,5,5]
BD=np.dtype([('side','<i4'),('score','<f4')]);
def ptr(x):return C.c_void_p(x.ctypes.data)
class OriginalV10:
 def __init__(self,root):
  root=Path(root).resolve();self.W={};self.R={};self.C={};self.H={};self.th={};self.r=load(root/'research.py',{'scores','neighbors'},dict(NAMES=NAMES));self.e=load(root/'expand.py',{'pack'},dict(EX=EX,scores=self.r['scores']));self.c=load(root/'correct.py',{'flip','scorepack'},dict(scores=self.r['scores']));self.lib=C.CDLL(str(root.parent/'v10_router.so'));self.F=self.lib.route10;self.F.restype=C.c_int;self.F.argtypes=[C.c_int]+[C.c_void_p]*8+[C.c_double,C.c_int,C.c_void_p]
  tree=ast.parse((root/'research.py').read_text());f=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='neighbors');f.name='density';f.args.args=f.args.args[:1];f.body=[x for x in f.body if not(isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='target')];loop=next(x for x in f.body if isinstance(x,ast.For));loop.body=loop.body[:6];f.body[-1]=ast.Return(ast.Name(id='density',ctx=ast.Load()));f.decorator_list=[ast.Call(ast.Name(id='njit',ctx=ast.Load()),[],[ast.keyword(arg='cache',value=ast.Constant(False))])];scope=dict(np=np,njit=njit);exec(compile(ast.fix_missing_locations(ast.Module(body=[f],type_ignores=[])),str(root/'research.py'),'exec'),scope);self.density=scope['density']
  f=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='load');stmts=[x for x in f.body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id in ('q','z')];assert len(stmts)==2
  f=ast.FunctionDef(name='basis',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=k) for k in ('x','new','v9','density')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=[ast.Assign([ast.Name('n',ast.Store())],ast.Call(ast.Name('len',ast.Load()),[ast.Name('x',ast.Load())],[])),*stmts,ast.Return(ast.Name('z',ast.Load()))],decorator_list=[]);scope={'np':np};exec(compile(ast.fix_missing_locations(ast.Module(body=[f],type_ignores=[])),str(root/'research.py'),'exec'),scope);self.basis=scope['basis']
  for m in range(1,10):
   self.C[m]=None if m==1 else lgb.Booster(model_file=str(root/f'coverage_{m}.txt'))
  for mode in range(2):
   a=pd.read_csv(root/f'calibration_{mode}.csv');b=pd.read_csv(root/f'expanded_calibration_{mode}.csv');c=pd.read_csv(root/f'corrected_calibration_{mode}.csv')
   for m in range(1,10):
    self.W[mode,m]=tuple(np.load(root/f'coeff_{mode}_{m}.npz')[k] for k in ('native','actual','perfect'));self.R[mode,m]=np.load(root/f'rank_{mode}_{m}.npz')['rank'];self.th[mode,m]=np.r_[a[a.month==m].threshold.to_numpy(),b[b.month==m].threshold.to_numpy(),c[c.month==m][['accuracy_buy','accuracy_sell','cash_buy','cash_sell','admission']].to_numpy().ravel()];assert self.th[mode,m].shape==(19,)
    self.H[mode,m]=[None,None] if m==1 else [lgb.Booster(model_file=str(root/f'correction_{mode}_{m}_{s}.txt')) for s in range(2)]
 def static(self,m,rows,parent,X,V9,geo,density=None):
  n=len(X);den=self.density(rows['dt'].copy())[-n:] if density is None else density;rows=rows[-n:];parent=parent[-n:];out=[];cov=np.full(n,.87,'f4') if m==1 else self.C[m].predict(geo[:,60:94],num_threads=1).astype('f4')
  for mode in (0,1):
   b=np.zeros(n,BD);b['side']=parent[:,2*mode];b['score']=parent[:,2*mode+1];base=np.where(b['side']>=0,b['side'],b['score']>0).astype('i1');z=self.basis(X[:,211*mode:211*mode+187].astype('f4'),geo[:,:60].astype('f4'),V9[:,:64].astype('f4'),den.astype('f4'));assert z.shape==(n,393);coef=self.W[mode,m];rank=self.R[mode,m];raw=np.column_stack([z@w for w in coef]);p=np.zeros(n,'f4');xx=np.column_stack([z[:,1:1+(z.shape[1]-37)//2],geo[:,60:94]]).astype('f4')
   if m>1:
    for s in (0,1):
     k=base==s
     if k.any():p[k]=self.H[mode,m][s].predict(xx[k],num_threads=1)
   th=self.th[mode,m];packs=self.r['scores'](rows,b,base,z,coef)+self.e['pack'](rows,b,base,z,coef,rank,cov)+[self.c['scorepack'](rows,b,base,z,coef,cov)];out.append(np.column_stack([z,raw,np.tanh(z@rank),cov,p,*packs,np.broadcast_to(th,(n,19)),self.c['flip'](base,p,th[14:16]),self.c['flip'](base,p,th[16:18])]))
  result=np.column_stack((geo,den,*out));assert result.shape==(n,1224);return result
 def route(self,r,base,parent,xx,th,typ):
  arr=[np.ascontiguousarray(x) for x in (r['dt'],r['t'],r['group'],base.astype('i1'),parent.astype('i1'),xx.astype('f4'),r['y'],r['valid'])];o=np.empty(len(r),'i1');n=self.F(len(r),*(ptr(x) for x in arr),float(th),typ,ptr(o));assert n>=0 and n==int((o>=0).sum());return o
 def policy(self,m,r,parent,static):
  res=[]
  for mode in (0,1):
   b=parent[:,2*mode].astype('i1');base=np.where(b>=0,b,parent[:,2*mode+1]>0).astype('i1');th=self.th[mode,m]
   if m==1:res.extend([b[-1]]*17);continue
   a=static[:,122*mode:122*(mode+1)];p=a[:,:120].reshape(-1,15,8);s0=a[:,120].astype('i1');s1=a[:,121].astype('i1');o=[self.route(r,base,b,p[:,k],th[k],typ)[-1] for k,typ in enumerate(TYPES+ET)];res.extend([*o,int(s0[-1]) if b[-1]>=0 else -1,int(s1[-1]) if b[-1]>=0 else -1,self.route(r,s0,b,p[:,14],th[18],0)[-1]])
  return np.array(res,'f8')
