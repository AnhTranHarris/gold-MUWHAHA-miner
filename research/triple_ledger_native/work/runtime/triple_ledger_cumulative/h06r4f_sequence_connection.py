"""4F original sequential stopping inputs, using native event journals.
No fitting, calibration, action publication or decision authority.
"""
import ast, ctypes as C
from collections import defaultdict, Counter
from pathlib import Path
from types import MappingProxyType
from inspect import signature
import numpy as np
W=Path(__file__).resolve().parent
D=next((W/'original_h06r_dependencies').glob('*CYCLE4F*'))
S,F,NA=28,29,-1000000000
LAT=(0,250,1000);MODES=('tick','structural','ledger','dual')
P=C.c_void_p;I=C.c_int;L=C.c_int64
# Import the original functions without executing the historical training driver.
_names=('basis','ridge','teach','memory','transform','fit_policy','predict')
_tree=ast.parse((D/'run.py').read_text());_defs=[n for n in _tree.body if isinstance(n,ast.FunctionDef) and n.name in _names]
assert {n.name for n in _defs}==set(_names)
ORIGINAL=dict(np=np,S=S,F=F,NA=NA);exec(compile(ast.Module(body=_defs,type_ignores=[]),str(D/'run.py'),'exec'),ORIGINAL)
def api(lib,n,args,ret=I):
 f=getattr(lib,n);f.argtypes=args;f.restype=ret;return f
def ro(a):
 a=np.ascontiguousarray(a);a.setflags(write=False);return a
def cash(q,f,e,s):return int(q['b'][f]-q['a'][e]-2 if s else q['b'][e]-q['a'][f]-2)
def scalar(x):return int(np.asarray(x).reshape(-1)[0])
class SequenceEvent:
 def __init__(self,lib,h,q,month,cutoff):
  self.lib,self.handle,self.q,self.month,self.cutoff=lib,h,q[:cutoff],month,cutoff
  if not 0<cutoff<=len(q):raise ValueError('4F quote frontier')
  if not api(lib,'hg_h06r4f_enable',[P])(h):raise RuntimeError('4F native enable failed')
 def finish(self):
  lib,h=self.lib,self.handle;count=api(lib,'hg_h06r4f_count',[P,I],L);n,m=count(h,0),count(h,1)
  ids=np.empty((n,15),'i4');x=np.empty((n,F),'f4');paths=np.empty((m,10),'i4')
  if not api(lib,'hg_h06r4f_copy',[P,P,P,L])(h,ids.ctypes.data,x.ctypes.data,n):raise RuntimeError('4F event copy')
  if not api(lib,'hg_h06r4f_paths',[P,P,L])(h,paths.ctypes.data,m):raise RuntimeError('4F path copy')
  self.rows=defaultdict(list);self.paths={}
  for r,z in zip(ids,x):
   trade,f,s,actual,j,slot,g,opened,request=map(int,r[:9]);assert 0<=f<j<self.cutoff and 0<=slot<S and g//3==s
   assert np.all((r[12:]>=0)==(r[9:12]!=NA));assert np.all((r[12:]==-1)|((r[12:]>j)&(r[12:]<self.cutoff)))
   self.rows[trade,s].append((ro(r),ro(z)))
  for p in paths:
   trade,f,s,last=map(int,p[:4]);assert 0<=f<last<self.cutoff and (trade,s) not in self.paths
   self.paths[trade,s]=ro(p)
  return dict(rows=n,paths=m,known_labels=int(np.count_nonzero(ids[:,9:12]!=NA)),fit_called=False,authority_changed=False)
 def block(self,p):
  trade,book,s=p['identity'];f=int(p['fill']);ready=int(p['ready']);assert f<ready<self.cutoff
  gr=p['grades']['reference'];known=bool(scalar(gr['known']));ex=scalar(gr['exit']) if known else -1
  # All source-contiguous path observations are retained separately; native
  # Actual is selected-side/open only; virtual books stop at their own endpoint.
  rows=self.rows.get((trade,s),());path=self.paths.get((trade,s));q=self.q
  x=np.zeros((S,F),'f4');o=np.full(S,-1,'i4');g=np.full(S,-1,'i1');y=np.full((S,3),NA,'i4')
  ex=min(ex,ready-1) if known else -1
  for r,z in rows:
   j,k=int(r[4]),int(r[5]);assert int(r[1])==f
   if j>=ready:continue
   if book==0:
    if int(r[3])!=s or not bool(r[7]):continue
   elif not known or j>ex:continue
   x[k]=z;o[k]=j-f;g[k]=r[6]
   valid=(r[12:]>=0)&(r[12:]<ready)
   # Observed native endpoint domain is distinct from full-window forensic.
   if known:valid&=r[12:]<=ex
   else:valid[:]=False
   y[k,valid]=r[9:12][valid]
  sign=-1 if book==2 else 1
  yy=y.copy();yy[yy!=NA]*=sign
  # Original scanner extrema exclude f+1. Recompute only on observed prefix
  # ending at this recipient's own maturity/endpoint, never across a gap.
  last=min(ex,ready-1,int(path[3])) if known and path is not None else f
  v=np.array([cash(q,f,j,s) for j in range(f+2,last+1)],dtype='i4')
  oracle=int(np.max(sign*v)) if len(v) else NA
  signed_oracle=int(np.max(v)) if len(v) else NA
  term=-1;tv=np.zeros(3,'i4');tk=np.zeros(3,bool)
  if path is not None and 0<=int(path[6])<=last:
   term=int(path[6])-f
   for l,e in enumerate(path[7:10]):
    if f<e<=last:tv[l]=sign*cash(q,f,int(e),s);tk[l]=True
  # Reference request is a relative ordinal, not a quote timestamp; source
  # own memory uses quote-domain cents, not real account booked cash.
  req=scalar(p['requests']['reference']) if 'requests' in p else -1
  owncash=scalar(gr['cash'])*sign if known else 0
  ownknown=known and req>0 and f+req<=ex
  return MappingProxyType(dict(identity=p['identity'],book=book,side=s,fill=f,ready=ready,sign=sign,
   data=tuple(ro(a) for a in (x,o,g,yy,np.array(oracle,'i4'),np.array(term,'i4'))),signed_labels=ro(y),signed_oracle=signed_oracle,
   terminal=(ro(tv),ro(tk)),own=(req,owncash,ownknown),observed_signed_cash=p.get('observed_signed_cash'),observed_exit=p.get('observed_exit')))
class SequenceReceiver:
 def __init__(self,parent,live,states,source=None):
  self.source=source
  self.parent,self.live=parent,live;self.states=states;self.cache={};self.lanes={};self.stats=Counter()
  for ident,p in parent.cache.items():
   if p is None:continue
   self.cache[ident]=live.block(p)
 def consume(self):
  for k,st in self.states.items():
   lane,origin=k;t=tuple(st.identity.teacher);ps=[self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,min(self.live.cutoff,self.parent.cutoff)) if p['identity'] in self.cache]
   assert all((p['book'],p['side'])==t and p['ready']<self.live.cutoff for p in ps)
   d=tuple(ro(np.stack([p['data'][i] for p in ps])) if ps else ro(np.empty(shape,dt)) for i,(shape,dt) in enumerate([((0,S,F),'f4'),((0,S),'i4'),((0,S),'i1'),((0,S,3),'i4'),((0,),'i4'),((0,),'i4')]))
   own=tuple(ro(np.asarray([p['own'][i] for p in ps],dtype=dt)) for i,dt in enumerate(('i4','i4',bool)))
   terminal=tuple(ro(np.stack([p['terminal'][i] for p in ps])) if ps else ro(np.empty((0,3),dt)) for i,dt in enumerate(('i4',bool)))
   times=ro(np.array([self.live.q['t'][p['fill']] for p in ps],'i8'))
   # Bind original function and shape contracts. No coefficient arrays are
   # invented; prior teacher and memory coefficients must exist before policy fit.
   self.lanes[k]=MappingProxyType(dict(teacher=t,data=d,own=own,terminal=terminal,times=times,paths=tuple(ps),learner=ORIGINAL['memory'],policy_modes=MODES,prior_coefficients_available=False))
   self.stats.update(recipient_paths=len(ps),nonempty=int(bool(ps)),landmarks=int((d[1]>=0).sum()),known_labels=int((d[3]!=NA).sum()))
  return dict(self.stats,lanes=len({k[0] for k in self.lanes}),recipient_origins=len(self.lanes),policy_interfaces=4*len(self.lanes),fit_called=False,authority_changed=False)
 def reference_inputs(self,key,origin,cutoff,population='source'):
  if self.source is None:raise RuntimeError('4F pinned reference provider unavailable')
  k=(key,origin);side=self.lanes[k]['teacher'][1]
  if not 0<cutoff<=self.live.cutoff:raise ValueError('4F reference frontier')
  return self.source.view(population,side,cutoff)
 def fit(self,*args,**kwargs):raise PermissionError('4F training disabled; source teacher and complete prior fold required')

class FrozenSequence:
 """Original historical model bank, retained only as a frozen reference.
 None of these weights become a newly trained Actual/Profit/Loss specialist.
 """
 def __init__(self,month):
  import hashlib,json
  self.month=month;name=f'models_{month}.npz';pin=json.loads((D/f'complete_{month}.json').read_text())['files'][name]
  if hashlib.sha256((D/name).read_bytes()).hexdigest()!=pin:raise ValueError('4F archived model hash')
  with np.load(D/name,allow_pickle=False) as z:self.bank={k:ro(z[k]) for k in z.files}
  self.gates=json.loads((D/f'gates_{month}.json').read_text())
  if month>1 and (set(self.bank)!=set(MODES)|{'teacher','memory'} or set(self.gates)!=set(MODES) or any(v is not None for v in self.gates.values())):raise ValueError('4F frozen archive identity')
 def forecast(self,x,g,slot,mode):
  if not self.bank:return None
  if not 0<=slot<S or not 0<=g<6 or mode not in MODES:raise ValueError('4F forecast identity')
  z=ORIGINAL['transform'](np.asarray(x,'f4').reshape(1,F),g,mode,self.bank['teacher'],self.bank['memory']);return ro((z@self.bank[mode][slot,g])[0])
 def requests(self,d,reference):
  out={'reference':ro(reference),'timer':d[-1]}
  for mode in MODES:
   if mode not in self.bank:continue
   out[mode+'_shadow']=ro(ORIGINAL['predict'](d,self.bank['teacher'],self.bank['memory'],mode,self.bank[mode],0))
   out[mode+'_gated']=ro(reference) # original sealed gates all closed
  return MappingProxyType(out)

class SequenceSource:
 """Exact original source-aligned and scheduled reference data contracts.
 Calls original scan, never original main or ridge; full raw/oracle dependencies
 required. These hindsight labels are not observations or settled Actual cash.
 """
 def __init__(self,provider):
  self.provider=provider;self.month=provider.month;self.q=provider.q;self.cache={};self.gap=np.r_[0,np.cumsum(np.diff(self.q['t'])>2000,dtype='i4')].astype('i4');self.frozen=FrozenSequence(self.month)
  self.native=C.CDLL(str(W/'h06r4f_original_exit.so'));self.scan=api(self.native,'scan',[P,I,P,P,P,I,P,P,P,P,P,P],None)
 def extract(self,f,s):
  f,s=np.ascontiguousarray(f,'i4'),np.ascontiguousarray(s,'i1');n=len(f)
  x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i4');g=np.full((n,S),-1,'i1');y=np.full((n,S,3),NA,'i4');best=np.full(n,NA,'i4');term=np.full(n,-1,'i4')
  self.scan(self.q.ctypes.data,len(self.q),self.gap.ctypes.data,f.ctypes.data,s.ctypes.data,n,x.ctypes.data,o.ctypes.data,g.ctypes.data,y.ctypes.data,best.ctypes.data,term.ctypes.data)
  return tuple(ro(a) for a in (x,o,g,y,best,term))
 def teacher_population(self):
  from h06r4u_pretraining import f4,verify_oracle
  verify_oracle(self.month);f,s,e=f4.ledger(self.month,self.q);n=len(f);ix=np.sort(np.random.default_rng(651600+self.month).choice(n,min(5000,n),False));f,s,e=f[ix],s[ix],e[ix]
  valid=(e>f+1)&(self.q['t'][e]-self.q['t'][f]<=30000)&(self.gap[e]==self.gap[f]);sr=np.where(valid,e-f-1,-1).astype('i4')
  return MappingProxyType(dict(data=self.extract(f,s),source_exit=ro(sr),times=ro(self.q['t'][f]),indices=ro(ix),side=ro(s),reference_only=True))
 def schedule_population(self,config):
  from h06r4c_pretraining import CONFIGS,immutable_npz
  f,s,_=self.provider.schedule(config);c=CONFIGS.index(config);m=self.month;r=immutable_npz(W/'original_h06r_cycle4c'/f'decisions_{m}.npz')[config].astype('i4')
  ix=np.sort(np.random.default_rng(451600+m+100*c).choice(len(f),min(len(f),8000 if c==0 else 2000),False))
  with np.load(D/f'decisions_{m}.npz',allow_pickle=False) as z:np.testing.assert_array_equal(ix,z[config+'_indices'])
  d=self.extract(f[ix],s[ix]);return MappingProxyType(dict(data=d,reference=ro(r[ix]),times=ro(self.q['t'][f[ix]]),side=ro(s[ix]),indices=ro(ix),requests=self.frozen.requests(d,r[ix]),reference_only=True))

 def view(self,population,side,cutoff):
  if side not in (0,1) or not 0<cutoff<=len(self.q):raise ValueError('4F source view frontier')
  if population not in self.cache:self.cache[population]=self.teacher_population() if population=='source' else self.schedule_population(population)
  p=self.cache[population];ready=np.searchsorted(self.q['t'],p['times']+30000,side='right');m=(ready<cutoff)&(p['side']==side)
  result={k:ro(v[m]) if isinstance(v,np.ndarray) else tuple(ro(a[m]) for a in v) if k=='data' else MappingProxyType({n:ro(a[m]) for n,a in v.items()}) if k=='requests' else v for k,v in p.items()}
  result['ready']=ro(ready[m]);return MappingProxyType(result)

def fold_bindings(lane,early_ms,split_ms,teacher_coefficients=None,memory_coefficients=None):
 """Prepare original chronological callable arguments, never execute fitting.
 Explicit month boundary supplied by the original full source population.
 """
 d=lane['data'];t=lane['times'];own=lane['own'];early=int(early_ms);split=int(split_ms)
 if early>=split:raise ValueError('4F chronology')
 mm=ro(t+30000<early);fm=ro((t>=early)&(t+30000<split));cm=ro(t>=split)
 # Native endpoint teachers are separate, with signed objectives preserved.
 sr=ro(np.where(own[2],own[0],-1).astype('i4'))
 return MappingProxyType(dict(teach=signature(ORIGINAL['teach']).bind(d,sr,mm),memory=signature(ORIGINAL['memory']).bind(d,own,mm),policies={m:signature(ORIGINAL['fit_policy']).bind(d,teacher_coefficients,memory_coefficients,m,fm,lane['terminal']) for m in MODES},calibration=cm,fit_mask=fm,early_mask=mm,prior_coefficients_available=teacher_coefficients is not None and memory_coefficients is not None))
