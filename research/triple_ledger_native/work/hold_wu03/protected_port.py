"""Original PLERCI V4/V5/R03 received-quote forecast bridge.
No new model, scoring rule, teacher or replacement hold learner."""
import ctypes as C, pathlib, sys, ast, json, os
from collections import Counter
import numpy as np
from hold_port import HoldPort,A
D=pathlib.Path(__file__).resolve().parent
R=D.parent/'runtime/triple_ledger_cumulative/original_plerci'
from original_plerci.prepare_forecasts import Protection,Fast
from original_plerci.transport_callback import make
from original_plerci.native_trail_bridge import DT
I=C.c_int;P=C.c_void_p;L=C.c_int64;F=C.c_double
PC=C.CFUNCTYPE(I,I,I,I,I,I,C.POINTER(C.c_float))
RELEASE=C.CFUNCTYPE(I,C.POINTER(F),I,I)
def ptr(a):return a.ctypes.data
def api(lib,n,args,ret=I):
 f=getattr(lib,n);f.argtypes=args;f.restype=ret;return f
class Prefix:
 """Exactly the source HFT07 prefix cumsum, extended from the previous
 received frontier rather than recomputing from the first quote."""
 def __init__(self,n):
  self.n=0;self.path=np.zeros(n,'f8');self.var=np.zeros(n,'f8');self.start=np.zeros(n,'i4')
 def __call__(self,q):
  n=len(q);k=max(1,self.n)
  if n>k:
   t=q['t'][k-1:n];mid=(q['b'][k-1:n].astype('f8')+q['a'][k-1:n])*.005;d=np.diff(mid)
   self.path[k:n]=np.cumsum(np.r_[self.path[k-1],np.abs(d)])[1:]
   self.var[k:n]=np.cumsum(np.r_[self.var[k-1],d*d])[1:]
   self.start[k:n]=np.maximum.accumulate(np.r_[self.start[k-1],np.where(np.diff(t)>2000,np.arange(k,n),0)])[1:]
  self.n=max(self.n,n);return self.path[:n],self.var[:n],self.start[:n]
class Protected:
 def __init__(self,q,m,capacity):
  self.q=q;self.m=m;self.ep=np.zeros((capacity*2,5),'f4');self.entry=np.zeros((capacity*2,16),'f4')
  self.fills=[];self.count=Counter();self.rows=[];self.cache={};self.current=-1;self.error=None
  self.src=Protection(q[:1],np.empty(0,'i4'),np.empty(0,'i1'),m)
  self.ca=C.CDLL(str(R/'plerci_capital/cadence.so'));self.ca.cadence.argtypes=[P,P,P,I,P]
  self.fast=[Fast(R/'plerci_capital'/f'entry_{m:02}_{k}.txt') for k in ['u0','u1','u2','u3','gap']]
  self.window=np.ascontiguousarray(np.loadtxt(R/'session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8'))
  self.prior=R/'trail_trajectory_prior.bin';self.xp=np.zeros(5,'f4')
  self.emptyshadow=np.zeros(1,DT) # nonempty pointer required by original mode-4 setup; cleared before first quote by enable_online
  self.callbacks=[];self.release_states=[];self.errors=[]
  if m>=4:
   # Native original callback body and both original frozen heads. No replacement decision.
   source=ast.parse((R/'reference_v4.py').read_text());node=next(x for x in source.body if isinstance(x,ast.ClassDef) and x.name=='Runtime');fn=next(x for x in node.body if isinstance(x,ast.FunctionDef) and x.name=='callback');env={'np':np,'IDX':self.src.IDX};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(R/'reference_v4.py'),'exec'),env);self.original_callback=env['callback']
  else:self.original_callback=None
 def issue(self,k,d,chosen,row):
  assert k*2+1<len(self.ep) and int(row['d'])==d
  # Exact seven reservation-state R99 unified scores: mode 1, provider kind 0.
  scores=np.asarray(row['x'][762:790],'f4').reshape(2,7,2)[0].ravel()
  assert np.isfinite(scores).all()
  x=np.r_[scores,int(row['p'][1]),chosen].astype('f4');self.entry[2*k:2*k+2]=x
  if chosen in (0,1):self.fills.append(d+1)
  xx=np.empty((2,38),'f4');i=np.array([d,d],'i4');sd=np.array([0,1],'i1');self.ca.cadence(ptr(self.q[:d+1]),ptr(i),ptr(sd),2,ptr(xx))
  self.ep[2*k:2*k+2]=[[mdl(v)[0] for mdl in self.fast] for v in xx];self.count['entry_cadence']+=2
 def forecast(self,trade,f,s,j,ev,dst):
  try:
   self.count['protection_requests']+=1
   if j!=self.current:self.cache.clear();self.current=j
   key=(f,s,j,ev)
   if key not in self.cache:
    q=self.q[:j+1];fs=np.array([f],'i4');ss=np.array([s],'i1')
    self.src.bind(q,fs,ss);ii=np.flatnonzero(self.src.j==j)
    assert len(ii)==1 and int(self.src.typ[ii[0]])==ev,(trade,f,s,j,ev,self.src.j,self.src.typ)
    # Source cadence includes selected offers strictly prior to this event,
    # with the same ordinal rule as the original vectorized source.
    n=np.searchsorted(self.fills,j,'left');hh=np.asarray(self.fills[:n],'i4');history=q['t'][hh]
    p=self.src.pred(0,int(ii[0]),j,history);self.cache[key]=p;self.count['native_original_forecasts']+=1;self.count[f'event_{ev}']+=1;self.count[f'side_{s}']+=1
    self.rows.append((trade,f,s,j,ev,*map(float,p)))
   np.ctypeslib.as_array(dst,shape=(65,))[:]=self.cache[key];return 1
  except Exception:
   import traceback;self.error=traceback.format_exc();print(self.error,flush=True);return 0
 def configure(self,lib,lane,hold_arrays):
  b=lambda n,a,r=I:api(lib,n,a,r)
  m=self.m
  b('configure_governor',[I,P,I],None)(2,ptr(self.window),len(self.window));b('configure_watchdog',[I],None)(1)
  b('configure_leverage',[F],None)(500.);b('configure_hold',[P,P,P,P,I],None)(*map(ptr,hold_arrays),3)
  b('configure_chain',[P],None)(ptr(self.src.chain));b('configure_capital',[P,P,I],None)(ptr(self.ep),ptr(self.xp),1)
  cl=self.src.cliff;b('configure_cliff',[P,P,P,I,I],None)(*((ptr(cl['nodes']),ptr(cl['roots']),ptr(cl['ends']),6,0) if cl is not None else (None,None,None,0,0)))
  # Original release callback and frozen transport support. Keep original
  # per-account counters and independent corrective vs Actual state.
  from types import SimpleNamespace
  class Heads:
   def __init__(self,heads):self.heads=heads
   def __call__(self,x):return np.array([h if isinstance(h,float) else h.predict(x.reshape(1,-1),num_threads=1)[0] for h in self.heads],'f8')
  src=self.src
  acc=SimpleNamespace(errors=[],n_release=0,n_veto=0)
  if m>=4:
   acc.cap=src.cap;acc.pflat={k:Heads(v[0]) for k,v in src.cap.models.items()};acc.dflat={k:Heads(v[0]) for k,v in src.cap.direct.models.items()};acc.groups={k:len(np.unique(v[1]['g'])) for k,v in src.cap.direct.models.items()}
  fn,counts,err,support=make(m,acc,self.original_callback,lambda v:None)
  cb=RELEASE(fn) if m>=4 or support['models'] else None
  self.release_states.append((counts,err,support,acc));self.callbacks.append(cb)
  b('configure_release',[I,I,I,I,I,P],None)(-1,-1,-1,0,2,C.cast(cb,P) if cb else None)
  b('hg_trail_set_variant',[I,F],None)(7 if m>=3 else 4,self.src.weight)
  if m>=3:assert b('hg_trail_load_prior',[C.c_char_p])(os.fsencode(self.prior))
  assert b('hg_trail_configure',[I,P,I,P,I,C.c_char_p])(lane,ptr(self.entry),len(self.entry),ptr(self.emptyshadow) if lane==4 else None,1 if lane==4 else 0,None)
 def connect(self,lib,h):
  cb=PC(self.forecast);self.callbacks.append(cb)
  assert api(lib,'hg_forward_protection_bind',[P,PC])(h,cb)
 def receipt(self,lib,h,o):
  assert self.error is None,self.error
  for c,e,s,acc in self.release_states:assert not e and not acc.errors,(e,acc.errors)
  stat=api(lib,'hg_event_stat',[P,I,I],L)
  data=dict(protection_counts=dict(self.count),native_protection_events=[int(api(lib,'hg_forward_protection_count',[P],L)(v)) for v in (h,o)],original_release=[dict(counts=c,support=s,cliff_release=a.n_release,cliff_veto=a.n_veto) for c,e,s,a in self.release_states],trail_variant=4 if self.m==2 else 7,actual_trail=[stat(h,0,k) for k in range(24)],corrective_trail=[stat(o,0,k) for k in range(24)],governor=[stat(h,2,k) for k in range(2)],watchdog=int(stat(h,3,0)),online_corrective=[api(lib,'hg_event_online_stat',[P,I],L)(h,k) for k in range(6)],original_loss_weight=self.src.weight,original_gap_buffer=self.src.buffer)
  for name in ('trail','watchdog','r03'):
   data[name+'_journal_count']=int(api(lib,f'hg_{name}_received_count',[P])(h))
  data['plerci_journal_count']=int(api(lib,'hg_plerci_count',[P])(h)) if hasattr(lib,'hg_plerci_count') else None
  return data
class FastHoldPort(HoldPort):
 def __init__(self,*args,prefix,**kwargs):
  self.prefix=prefix;super().__init__(*args,**kwargs)
 def forecast(self,*args):
  old=A.prefix;A.prefix=self.prefix
  try:return super().forecast(*args)
  finally:A.prefix=old
