"""V17 original structural and regime inference with immutable archived heads; no fit."""
import ast,ctypes as C
from pathlib import Path
import numpy as np,pandas as pd
from v9_source import load
ROOT=Path(__file__).resolve().parent; SRC=ROOT/'original_v17';RATE=[.84130026,.80501099]
CFG=[('R101_buy',0,0,1),('R102_sell',0,0,2),('R103_joint_struct',0,0,3),('R104_direct',1,0,3),('R104_unified',1,1,3),('R105_volume',1,0,3),('R105_cash',2,1,3)]
CFG2=[('R106_buy_htf',0,0,1),('R107_sell_htf',0,0,2),('R108_joint_htf',0,0,3),('R109_value_htf',1,0,3),('R109_volume_htf',1,0,3),('R109_unified_htf',1,1,3)]
NAMES=[v[0] for v in CFG]+['R101_buy_correction','R102_sell_correction']+[v[0] for v in CFG2]+['R106_buy_htf_correction','R107_sell_htf_correction']
WIDTH=1340;POLICIES=34;TARGETS=12
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);assert D.itemsize==48

def frozen_function(path,name,scope,regime=False):
    f=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
    loop=next(n for n in f.body if isinstance(n,ast.For));cut=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.For))
    keys={'W':'global','Ac':'actual','V':'virtual','C0':'paired'} if regime else {'W':'struct','Ac':'actual','Vi':'virtual','G':'value'}
    loop.body=ast.parse('\n'.join(f'{v}=H[f"{k}{{s}}"]' for v,k in keys.items())).body+loop.body[cut:]
    # Source save and return share a line, but are separate AST statements.
    f.body=[n for n in f.body if not (isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='savez_compressed')]
    exec(compile(ast.fix_missing_locations(ast.Module(body=[f],type_ignores=[])),str(path),'exec'),scope);return scope[name]
class OriginalV17:
 def __init__(self):
    self.lib=C.CDLL(str(ROOT/'v17_engine.so'));lib=self.lib
    lib.route.argtypes=[C.c_int]+[C.c_void_p]*5+[C.c_int,C.c_int,C.c_void_p];lib.route.restype=None
    lib.branch.argtypes=[C.c_int]+[C.c_void_p]*9;lib.branch.restype=None
    rng=np.random.default_rng(1701);A=rng.normal(0,.22,(156,32)).astype('f4');phase=rng.uniform(-np.pi,np.pi,32).astype('f4')
    self.r=load(SRC/'research.py',{'basis','statefeat','route','branch','sample','history'},dict(A=A,phase=phase,lib=lib));self.g=load(SRC/'regime_research.py',{'hx','hist'},dict(sample=self.r['sample']));self.pred=frozen_function(SRC/'research.py','predict',dict(self.r,RATE=RATE));self.reg=frozen_function(SRC/'regime_research.py','predict2',dict(self.g,RATE=RATE),True)
    self.H={};self.G={};self.th={};self.fb={}
    for m in range(1,10):
     c=pd.concat([pd.read_csv(SRC/f'calibration_{m}.csv'),pd.read_csv(SRC/f'regime_calibration_{m}.csv')])
     for mode in range(2):
      a=c[c.schedule==mode].set_index('model').loc[NAMES];self.th[mode,m]=a[['buy','sell']].to_numpy();self.fb[mode,m]=a.fallback.to_numpy(bool)
      if m>1:
       H=dict(np.load(SRC/f'heads_{mode}_{m}.npz'));assert np.array_equal(A,H['A']) and np.array_equal(phase,H['phase']);self.H[mode,m]=H;self.G[mode,m]=dict(np.load(SRC/f'regime_heads_{mode}_{m}.npz'))
    self.month=0;self.rows=[];self.ids={};self.slots=np.full((2,17,3),-1,'i8')
    self.step=C.CDLL(str(ROOT/'v17_step.so')).v17_route_step;self.step.argtypes=[C.c_int64,C.c_int64,C.c_int8,C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_void_p];self.step.restype=C.c_int
 def static(self,m,geo,top,htf,pop):
    x=np.column_stack([np.asarray(geo,'f4').reshape(-1,72),np.asarray(top,'f4').reshape(-1,84)]);h=np.asarray(htf,'f4').reshape(-1,84);n=len(x);a=dict(x=x,pop=np.asarray(pop,'i4').reshape(-1),f=np.arange(n));j=slice(None);bs=[self.r['basis'](a,s,j) for s in range(2)];gs=[self.g['hx'](a,s,j,h) for s in range(2)];z=[x,h,*bs,*gs]
    for mode in range(2):
     sc=np.zeros((3,n,7,2),'f4');co=np.zeros((n,2),'f4');q=np.zeros((n,2),'f4');r=q.copy();rg=np.zeros((2,n,7,2),'f4')
     if m>1:
      sc,co=self.pred(a,self.H[mode,m],mode,m);q,r=self.reg(a,h,self.G[mode,m],mode,m);rg[0]=q[:,None,:];rg[1]=.65*sc[1]+.35*rg[0]
     z += [sc.transpose(1,0,2,3).reshape(n,42),co,q,r,rg.transpose(1,0,2,3).reshape(n,28)]
    out=np.column_stack(z);assert out.shape==(n,WIDTH),out.shape;assert np.isfinite(out).all();return out
 def batch(self,m,a,Z):
    n=len(Z);out=[]
    for mode in range(2):
     p=np.ascontiguousarray(a['p'][:,mode],'i1');z=Z[:,1188+76*mode:1264+76*mode].astype('f4');sc=z[:,:42].reshape(n,3,7,2);corr=z[:,42:44];rc=z[:,46:48];rg=z[:,48:].reshape(n,2,7,2);th=self.th[mode,m];fb=self.fb[mode,m];o=[]
     for i,(_,k,um,al) in enumerate(CFG):o.append(p.copy() if fb[i] else self.r['route'](a,p,sc[:,k],th[i],um,al))
     for i,s in [(7,0),(8,1)]:
      v=p.copy();v[(p==1-s)&(corr[:,s]>th[i,s])]=s;o.append(v)
     for i,(_,k,um,al) in enumerate(CFG2,9):o.append(p.copy() if fb[i] else self.r['route'](a,p,rg[:,k],th[i],um,al))
     for i,s in [(15,0),(16,1)]:
      v=p.copy();v[(p==1-s)&(rc[:,s]>th[i,s])]=s;o.append(v)
     out.extend(o)
    return np.column_stack(out).astype('i4')
 def arrays(self):
    r=self.rows;a={k:np.ascontiguousarray([v[k] for v in r],dt) for k,dt in [('dt','i8'),('t','i8'),('p','i1'),('y','i4'),('pop','i4')]};a['f']=np.array([v['d']+1 for v in r],'i4');Z=np.array([v['z'] for v in r],'f4');a['x']=Z[:,:156];return a,Z
 def policy(self,m,d,dt,t,pop,p,z):
    if m!=self.month:self.month=m;self.rows=[];self.ids={};self.slots.fill(-1)
    self.ids[d]=len(self.rows);self.rows.append(dict(d=d,dt=dt,t=t,pop=pop,p=p.copy(),z=z.copy(),y=np.array([0,-100000,-100000],'i4'),mature=False))
    if m==1:return np.repeat(p,17).astype('i4')
    return self.admit(m,dt,t,p,z)
 def admit(self,m,dt,t,p,Z):
    o=[]
    for mode in range(2):
     z=Z[1188+76*mode:1264+76*mode].astype('f4');sc=z[:42].reshape(3,7,2);corr=z[42:44];rc=z[46:48];rg=z[48:].reshape(2,7,2);th=self.th[mode,m];fb=self.fb[mode,m];v=int(p[mode])
     for i,(_,k,um,al) in enumerate(CFG):o.append(v if fb[i] else self.step(dt,t,v,sc[k].ctypes.data,th[i].ctypes.data,um,al,self.slots[mode,i].ctypes.data))
     for i,s in [(7,0),(8,1)]:o.append(s if v==1-s and corr[s]>th[i,s] else v)
     for i,(_,k,um,al) in enumerate(CFG2,9):o.append(v if fb[i] else self.step(dt,t,v,rg[k].ctypes.data,th[i].ctypes.data,um,al,self.slots[mode,i].ctypes.data))
     for i,s in [(15,0),(16,1)]:o.append(s if v==1-s and rc[s]>th[i,s] else v)
    return np.asarray(o,'i4')
 def branch(self,m,a,Z,mode):
    z=Z[:,1188+76*mode:1264+76*mode].astype('f4');sc=z[:,14:28].reshape(-1,7,2);th=self.th[mode,m][5];p=np.ascontiguousarray(a['p'][:,mode],'i1')
    if self.fb[mode,m][5]:sc=np.zeros_like(sc);th=np.array([np.inf,np.inf])
    co,st,own=self.r['branch'](a,p,sc,th);return np.column_stack([co,st,own])
 def teach(self,m,d,kind,y):
    i=self.ids[d];r=self.rows[i];r['y']=y.copy();r['mature']=True
    if not kind:return None
    # Only the prefix up to the source branch horizon may affect this teacher.
    assert all(x['mature'] for x in self.rows[i:] if x['dt']<=r['dt']+90000 and x['t']-x['dt']<=2000),'premature branch'
    a={k:np.ascontiguousarray([v[k] for v in self.rows],dt) for k,dt in [('dt','i8'),('t','i8'),('p','i1'),('y','i4')]}
    out=[]
    for mode in range(2):
     if self.fb[mode,m][5]:sc=np.zeros((len(self.rows),7,2),'f4');th=[np.inf,np.inf]
     else:sc=np.asarray([v['z'][1202+76*mode:1216+76*mode] for v in self.rows],'f4').reshape(-1,7,2);th=self.th[mode,m][5]
     co,st,own=self.r['branch'](a,np.ascontiguousarray(a['p'][:,mode],'i1'),sc,th);out.extend([*co[i],st[i],own[i]])
    return np.asarray(out,'f8')
