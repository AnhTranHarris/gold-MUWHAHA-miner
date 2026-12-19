"""4E common-clock event forecasts and paired execution evidence.
The original transfer is an empirical previous-month forecast, not a policy.
Native states are distinct from archived reference states. No native fitting.
"""
import ast,ctypes as C
from dataclasses import dataclass
from types import MappingProxyType
from collections import Counter
from inspect import signature
import numpy as np,pandas as pd
from h06r4e_source import W,D,A,T,AGES,HS,LS,KEYS,IDX,COL,BASE,raw,gaps,frame,ptr
from h06r4n_event_connection import LANES,lane_teacher
from h06r4r_event_consumer import api
P=C.c_void_p;I=C.c_int;CB=C.CFUNCTYPE(I,*([I]*15));KEY_INDEX={k:i for i,k in enumerate(KEYS)}
MODELS=('actual_base','actual_context','ledger_context','direct25','contrast25');TARGETS=tuple(T['TARGETS'])
# Extract original challenger choice and clipping from transfer.py verbatim.
fn=next(n for n in ast.parse((D/'transfer.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='main');mode_loop=next(n for n in ast.walk(fn) if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='model');target_loop=next(n for n in mode_loop.body if isinstance(n,ast.For));stmts=target_loop.body[:2];assert isinstance(stmts[0],ast.Assign) and isinstance(stmts[1],ast.If)
loc=ast.parse('def challenger(x,model,t):\n    return p').body[0];loc.body=stmts+[ast.Return(value=ast.Name(id='p',ctx=ast.Load()))];env={};exec(compile(ast.fix_missing_locations(ast.Module(body=[loc],type_ignores=[])),str(D/'transfer.py'),'exec'),env);challenger=env['challenger']

def readonly(a):
 a=np.ascontiguousarray(a);a.setflags(write=False);return a

def table_from_stats(stats):
 a=pd.concat([BASE,pd.DataFrame(stats,columns=COL)],axis=1);return a[a.eligible>0].copy()

def forecast_table(previous,source):
 """Original predict() consumes past sufficient stats only; no current labels."""
 if previous.empty or source.empty:return None
 x=BASE.copy()
 for c in COL:x[c]=np.nan # schema only; not outcomes, never read as a target
 x=T['predict'](previous,x,'actual');x=T['predict'](source,x,'ledger')
 out=np.stack([np.column_stack([challenger(x,m,t).to_numpy() for t in TARGETS]) for m in MODELS],axis=1)
 assert np.isfinite(out).all();return readonly(out)

def archived_bank(month):
 if month==1:return None
 p=pd.read_csv(D/f'atlas_{month-1}.csv');return forecast_table(p[p.config=='R99 broad'],p[p.config=='source'])

@dataclass(frozen=True)
class AtlasIdentity:
 lane:tuple;origin:str;teacher:tuple;month:int;prior_month:int;prior_frontier:int
@dataclass(frozen=True)
class AtlasState:
 identity:AtlasIdentity
 # No trained native table installed during connection-only development.
 stats:object=None

def empty_states(month):
 for lane in LANES:
  for origin in ('own','peer'):
   if origin=='peer' and lane[2]<0:continue
   yield AtlasState(AtlasIdentity(lane,origin,lane_teacher(lane,origin),month,month-1,0))

def validate_state(s,month):
 if not isinstance(s,AtlasState):raise ValueError('typed 4E state required')
 i=s.identity
 if (i.teacher,i.month,i.prior_month)!=(lane_teacher(i.lane,i.origin),month,month-1):raise ValueError('4E identity or chronology')
 if s.stats is None:
  if i.prior_frontier!=0:raise ValueError('4E empty state must not claim prior support')
 else:
  if i.prior_month<1 or i.prior_frontier!=len(raw(i.prior_month)):raise ValueError('complete prior native frontier required')
  a=s.stats
  if not isinstance(a,np.ndarray) or a.shape!=(len(KEYS),len(COL)) or a.dtype!=np.dtype('int64') or a.flags.writeable:raise ValueError('immutable exact sufficient-statistic bank required')
  if np.any(a[:,0]<a[:,1]) or np.any(a[:,:2]<0) or np.any(a[:,3:]<0) or np.any(a[:,4:]>a[:,1,None]):raise ValueError('invalid 4E counts')
  if np.any(a[BASE.side.to_numpy()!=i.teacher[1]]):raise ValueError('cross-side 4E statistics')
 return i.lane,i.origin

def scalar_key(q,f,s,j,ai):
 """Independent original 4E geometry on an actual physical prefix."""
 assert len(q)==j+1 and f<j and q['t'][j]>=q['t'][f]+AGES[ai]
 seq=q['b'][f]-q['a'][f:j+1]-2 if s else q['b'][f:j+1]-q['a'][f]-2
 v,hi,lo=int(seq[-1]),int(seq.max()),int(seq.min());st=2 if v>0 else int(np.any(seq>0));rng=max(1,hi-lo);sg=1-2*s
 j1=max(f,int(np.searchsorted(q['t'],q['t'][j]-1000))-1);j3=max(f,int(np.searchsorted(q['t'],q['t'][j]-3000))-1)
 d1=sg*int(q['a'][j]+q['b'][j]-q['a'][j1]-q['b'][j1]);d3=sg*int(q['a'][j]+q['b'][j]-q['a'][j3]-q['b'][j3]);ren=2 if d1>0 and d3>0 else 0 if d1<0 and d3<0 else 1
 fib=int(1000*(hi-v)>=382*rng) if st==2 else int(1000*(v-lo)>=618*rng);sp=int(q['a'][j]-q['b'][j]>q['a'][f]-q['b'][f])
 return (AGES[ai],s,st,int(lo<=-100),ren,fib,sp),(v,hi,lo)

def cash(q,f,j,s):return int(q['b'][f]-q['a'][j]-2 if s else q['b'][j]-q['a'][f]-2)

def accum(a,key,known,now,later,sign=1):
 row=a[KEY_INDEX[key]];row[0]+=1
 if known:
  now,later=sign*now,sign*later;d=later-now;row[1:]+=[1,d,d*d,int(later>0),int(d>25),int(d<-25),int(now>0)]

def score_rows(a,forecasts):
 """Original sufficient-statistic SSE, conditional known and eligible denominators."""
 rows=[]
 for m,model in enumerate(MODELS):
  for t,(target,n,d) in enumerate(zip(TARGETS,T['NUM'],T['DEN'])):
   if forecasts is None:rows.append(dict(model=model,target=target,available=False,sse=None,denominator=None));continue
   pred=forecasts[:,m,t];num=a[:,COL.index(n)];den=a[:,COL.index(d)];sq=a[:,3] if target=='cash' else num
   sse=sq-2*pred*num+pred*pred*den;rows.append(dict(model=model,target=target,available=True,sse=float(sse.sum()),denominator=int(den.sum())))
 return rows

class AtlasEvent:
 def __init__(self,lib,h,month,cutoff,states=None,received=None):
  self.lib=lib;self.handle=h;self.month=month;self.q=raw(month)[:cutoff] if received is None else received.view(month,cutoff);self.cutoff=cutoff;self.gap=gaps(self.q);self.events={};self.trades={};self.journal={};self.last=-1;self.error=None;self.routes=Counter();self.bank=archived_bank(month);self.states={};self.native_banks={};self.prefix_checks=0
  p=pd.read_csv(D/f'atlas_{month-1}.csv') if month>1 else None
  for s in (empty_states(month) if states is None else states):
   k=validate_state(s,month)
   if k in self.states:raise ValueError('duplicate 4E recipient')
   self.states[k]=s
   self.native_banks[k]=None if s.stats is None else forecast_table(table_from_stats(s.stats),p[p.config=='source'])
  self.cb=CB(self.observe);assert api(lib,'hg_h06r4e_bind',[P,CB])(h,self.cb)
 def observe(self,trade,f,s,j,actual,actual_open,ai,st,ad,ren,fib,sp,v,hi,lo):
  try:
   assert self.last<=j<self.cutoff and f<j;self.last=j;k=(trade,s,ai);assert k not in self.events
   key,marks=scalar_key(self.q[:j+1],f,s,j,ai);assert key==(AGES[ai],s,st,ad,ren,fib,sp) and marks==(v,hi,lo);self.prefix_checks+=10
   eligible=[(hz,lat) for hz in HS if self.q['t'][j]+hz<=self.q['t'][f]+29000 for lat in LS];keys=[KEY_INDEX[(*key,hz,lat)] for hz,lat in eligible]
   teachers={(1,s),(2,s)}
   if actual==s and actual_open:teachers.add((0,s))
   routes=tuple(k for k,stt in self.states.items() if stt.identity.teacher in teachers)
   self.routes.update(routes);self.events[k]=dict(trade=trade,fill=f,side=s,age=ai,event=j,actual=actual,actual_open=bool(actual_open),key=key,eligible=tuple(eligible),forecast=None if self.bank is None else readonly(self.bank[keys]),native={r:None if self.native_banks[r] is None else readonly(self.native_banks[r][keys]) for r in routes});self.trades[trade,s]=f
   return 1
  except Exception as e:self.error=repr(e);return 0
 def finish(self,origins):
  """Verify all journaled native labels against the unchanged original scanner."""
  assert self.error is None,self.error
  count=api(self.lib,'hg_h06r4e_count',[P,I],C.c_int64);assert count(self.handle,0)==len(self.events);n=count(self.handle,1);a=np.empty((n,11),'i4');assert api(self.lib,'hg_h06r4e_copy',[P,P,C.c_int64])(self.handle,ptr(a),n)
  for trade,s,j,ai,hz,lat,im,tr,la,v0,v1 in a.tolist():
   k=(trade,s,ai);e=self.events[k];f=e['fill'];assert e['event']==j and (hz,lat) in e['eligible'];assert j<im<=la<self.cutoff and j<tr<la and (trade,s,ai,hz,lat) not in self.journal
   assert self.gap[f]==self.gap[im]==self.gap[la] and self.q['t'][tr]<=self.q['t'][f]+29000 and self.q['t'][la]<=self.q['t'][f]+30000
   assert tr==int(np.searchsorted(self.q['t'],self.q['t'][j]+hz));assert im==max(j+1,int(np.searchsorted(self.q['t'],self.q['t'][j]+lat))) and la==max(tr+1,int(np.searchsorted(self.q['t'],self.q['t'][tr]+lat)))
   assert (v0,v1)==(cash(self.q,f,im,s),cash(self.q,f,la,s));self.journal[trade,s,ai,hz,lat]=(im,tr,la,v0,v1)
  verified=Counter()
  for trade,s,f in origins:
   q=self.q;mat,obs=self.path_stats(trade,s,ready=len(q),include=lambda ev:True)
   ff=np.array([f],'i4');ss=np.array([s],'i1');a,b=A['native'](q,self.gap,ff,ss);c,d=A['independent'](q,self.gap,ff,ss)
   np.testing.assert_array_equal(mat,a);np.testing.assert_array_equal(obs,b);np.testing.assert_array_equal(a,c);np.testing.assert_array_equal(b,d)
   verified.update(paths=1,eligible=int(mat[:,0].sum()),known=int(mat[:,1].sum()),landmarks=int(obs[:,1].sum()),scalar_contract_checks=48)
  return dict(verified,events=len(self.events),resolved=len(self.journal),prefix_coordinates=self.prefix_checks,recipient_origins=len(self.routes),native_state_reads=sum(self.routes.values()),fit_called=False,authority_changed=False)
 def path_stats(self,trade,side,ready,include,sign=1):
  mat=np.zeros((len(KEYS),len(COL)),'i8');obs=np.zeros((len(AGES),2),'i8');obs[:,0]=1
  for ai in range(len(AGES)):
   ev=self.events.get((trade,side,ai))
   if ev is None or ev['event']>=ready or not include(ev):continue
   obs[ai,1]+=1
   for hz,lat in ev['eligible']:
    witness=self.journal.get((trade,side,ai,hz,lat));known=witness is not None and witness[2]<ready
    accum(mat,(*ev['key'],hz,lat),known,0 if not known else witness[3],0 if not known else witness[4],sign)
  return mat,obs
