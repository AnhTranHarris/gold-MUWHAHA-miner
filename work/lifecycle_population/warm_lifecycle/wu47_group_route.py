"""Exact event-owned group dispatch for independent H06 and source specialists.
A model head is omitted only when the original assignment's index set is empty.
Nonempty head math, order, dtype, dimensions, weights, and identities are unchanged.
No caching across received frontiers or future access.
"""
import inspect,textwrap,ast
from collections import Counter
import numpy as np
STATS=Counter()
def patch(g,name,changes,source=None):
    old=g[name];source=SOURCES.get(id(g),source)
    if source is None:src=textwrap.dedent(inspect.getsource(old))
    else:
        text=source.read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name);src=ast.get_source_segment(text,node)
    for a,b in changes:
        if src.count(a)!=1:raise RuntimeError((old.__module__,name,a,src.count(a)))
        src=src.replace(a,b,1)
    local={};g['_wu47_stats']=STATS
    exec(compile(src,'<WU47 exact '+name+'>','exec'),g,local)
    g[name]=local[name]
    return old
def install():
    from h06r4u_pretraining import U,D as UD
    from h06r4n_source import N,D as ND
    from h06r4r_pretraining import R,R4
    from h06r4r_complete_calibration import _ORIGINAL
    global SOURCES;SOURCES={id(U):UD/'run.py',id(N):ND/'run.py',id(R):R4/'run.py',id(_ORIGINAL):R4/'run.py'}
    patch(U,'teacher',[
        ('for (a,j),w in co.items():ii=g==a;p[ii,j]=np.clip(pred(x[ii],w),-5,5)', '''present=set(g.tolist());masks={a:g==a for a in present}
 for (a,j),w in co.items():
  if a not in present:
   _wu47_stats['4U_teacher_empty_heads']+=1;continue
  ii=masks[a];p[ii,j]=np.clip(pred(x[ii],w),-5,5)''')])
    patch(U,'predict',[
        ('for (a,j),w in co.items():\n  k=(g==a)&(z[\'o\']>0);p=pred(x[k],w);v[k,j]=np.where(p[:,1]>=.96,p[:,0],-1e9)', '''valid=z['o']>0;present=set(g[valid].tolist());masks={a:(g==a)&valid for a in present}
 for (a,j),w in co.items():
  if a not in present:
   _wu47_stats['4U_policy_empty_heads']+=1;continue
  k=masks[a];p=pred(x[k],w);v[k,j]=np.where(p[:,1]>=.96,p[:,0],-1e9)''')])
    patch(N,'design',[
        ('for k,w in tc.items():\n   a=g==k;pp[a]=np.clip(hh.pred(b[a],w),0,1)', '''present=set(g.tolist())
  for k,w in tc.items():
   if k not in present:
    _wu47_stats['4N_teacher_empty_heads']+=1;continue
   a=g==k;pp[a]=np.clip(hh.pred(b[a],w),0,1)''')])
    patch(N,'predict',[
        ('for g,w in co.items():\n  ix=np.flatnonzero(z[\'g\']==g);out[ix]=hh.pred(design(z,ix,mode,tc),w)[:,0]', '''present=set(z['g'].tolist())
 for g,w in co.items():
  if g not in present:
   _wu47_stats['4N_policy_empty_heads']+=1;continue
  ix=np.flatnonzero(z['g']==g);out[ix]=hh.pred(design(z,ix,mode,tc),w)[:,0]''')])
    # Source and independently bound original learner namespaces both retain
    # their own original kernels and model identities.
    for g in (R,) if _ORIGINAL is R else (R,_ORIGINAL):
        patch(g,'hazardpred',[
            ("for g,w in co.items():\n  ix=np.flatnonzero(z['g']==g);", """present=set(z['g'].tolist())
 for g,w in co.items():
  if g not in present:
   _wu47_stats['4R_hazard_empty_heads']+=1;continue
  ix=np.flatnonzero(z['g']==g);""")])
        patch(g,'policy',[
            ("for g,w in co.items():\n  k=z['g']==g;v[k]=pred(X[k],w)", """present=set(z['g'].tolist())
 for g,w in co.items():
  if g not in present:
   _wu47_stats['4R_policy_empty_heads']+=1;continue
  k=z['g']==g;v[k]=pred(X[k],w)""")])
    # V16 live source: original BUY/SELL basis is shared across the two
    # original scheduling domains, each retains distinct matrices and weights.
    from v16_source import OriginalV16
    old=OriginalV16.static
    src=textwrap.dedent(inspect.getsource(old))
    a='for mode in range(2):';b='geometry={}\n for mode in range(2):'
    assert src.count(a)==1;src=src.replace(a,b)
    a="F=self.r['statefeat'](b,st);g=F[j]@H[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];sc[j,0,st,s]=quality"
    b="""key=(s,st)
     if key not in geometry:geometry[key]=self.r['statefeat'](b,st)
     else:_wu47_stats['V16_duplicate_geometry_matrices']+=1
     F=geometry[key];g=F[j]@H[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];sc[j,0,st,s]=quality"""
    assert src.count(a)==1;src=src.replace(a,b)
    g=dict(old.__globals__,_wu47_stats=STATS);exec(compile(src,'<WU47 V16 shared immutable geometry>','exec'),g);OriginalV16.static=g['static']
def receipt():return dict(STATS)
