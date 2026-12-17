"""Read-only H04 economic and microstructure teacher/learner contracts.
Original C++ scanners, Python grade/basis/inference/selection routines are reused.
No original fit/model function is invoked; all outcomes remain source references.
"""
import ast,ctypes as C,hashlib,json,zipfile
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd
from h03_pretraining import Record,H03Source,freeze,ro,W,SCHEDULES
D=W/'original_h04/HybridGate_H04_EXECUTABLE_ECONOMICS'
NA=-1000000000;S=5;A=8;F=28;FF=40;MF=36;K=6
FAMILIES=('economic_forecast','economic_target','execution_frontier','micro_forecast','micro_target','friction')
PINS=json.loads((D/'dependencies.json').read_text());ptr=lambda x:x.ctypes.data
# Execute only the named original definitions and literal policy declarations.
# The original run/fit/model methods and module-level path side effects are excluded.
def original_defs(path,names,constants,namespace):
 tree=ast.parse(path.read_text());body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names or isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in constants]
 assert {n.name for n in body if isinstance(n,ast.FunctionDef)}==set(names)
 exec(compile(ast.Module(body=body,type_ignores=[]),str(path),'exec'),namespace)
 return namespace
lib=C.CDLL(str(W/'h04_original_engine.so'));lib.scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int]+[C.c_void_p]*6;lib.scan.restype=None
ML=C.CDLL(str(W/'h04_original_micro.so'));ML.micro.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p];ML.micro.restype=None
G=original_defs(D/'research.py',('scan','gaps','grade','basis','predict','select','diagnostics'),('POL',),dict(np=np,C=C,lib=lib,ptr=ptr,NA=NA,S=S,A=A,F=F,FF=FF))
M=original_defs(D/'micro.py',('collect','predict','select'),('P',),dict(np=np,ML=ML,ptr=ptr,MF=MF,K=K))
TH=(5,10,20,35,60,100);MTH=(0,1,2,5,10,20)

def sha(path):return hashlib.file_digest(open(path,'rb'),'sha256').hexdigest()
def immutable_npz(path):
 with np.load(path,allow_pickle=False) as z:return {k:ro(z[k]) for k in z.files}

def grades(q,f,s,r,req,tp):
 g=G['gaps'](q);base,bk,ee=G['grade'](q,g,f,s,r)
 vals=np.empty(req.shape,'i8');known=np.empty(req.shape,bool);settle=np.empty(req.shape,'i4')
 for k in np.ndindex(req.shape[1:]):
  idx=(slice(None),)+k;v,k0,e=G['grade'](q,g,f,s,req[idx],None if tp is None else tp[idx]);vals[idx]=v;known[idx]=k0;settle[idx]=e
 return base,bk,ee,vals,known,settle

class H04Source:
 def __init__(self,raw,month):
  self.month=int(month);self.q=np.memmap(raw,freeze.Q,'r');self.raw=Path(raw)
  expected=next(x['sha256'] for x in PINS if x['file'].endswith(f'month{month:02}.bin'));assert hashlib.sha256(memoryview(self.q)).hexdigest()==expected
  self.econ=immutable_npz(D/f'model_{month}.npz');self.micro=immutable_npz(D/f'micro_model_{month}.npz')
  assert self.econ['co'].shape==(5,6,8,40) and self.micro['co'].shape==(6,6,36)
 def schedule(self,name):
  a=freeze.load_entries(self.month,name);f=ro(a['fill_ordinal'].astype('i4'));s=ro(a['side'].astype('i1'));q=self.q
  assert np.array_equal(q['t'][f],a['fill_ms']) and np.array_equal(q['b'][f],a['fill_bid_cents']) and np.array_equal(q['a'][f],a['fill_ask_cents'])
  p=W/'original_h03';r=immutable_npz(p/f'refine_decisions_{self.month}.npz')['ordered_initial'] if name=='R99 broad' else immutable_npz(p/'h01_dependency'/f'decisions_{self.month:02}.npz')[name.replace(' ','_')+'_timer28_request']
  assert len(r)==len(f);return f,s,ro(r.astype('i2'))
 def source_anchors(self):
  # Original H04 source-anchor population is exclusively latency diagnostics.
  f,s=H03Source(self.raw,self.month).source_anchors();return f,s,ro(np.full(len(f),-1,'i2'))
 def data(self,name,cutoff=None):
  c=len(self.q) if cutoff is None else int(cutoff)
  if not 1<c<=len(self.q):raise ValueError('H04 quote frontier')
  f,s,r=self.source_anchors() if name=='source' else self.schedule(name);n=np.searchsorted(f,c-1);q=self.q[:c];f,s,r=f[:n],s[:n],r[:n]
  d=G['scan'](q,f,s,r);return q,f,s,r,d
 def original_fit_inputs(self,decision_month):
  if decision_month!=self.month+1 or decision_month>9:raise ValueError('original H04 previous-month fit only')
  q,f,s,r,d=self.data('R99 broad');x,req,cash,tp,stage,diag=d;g=G['gaps'](q);base,bk,_=G['grade'](q,g,f,s,r);days=q['t'][f]//86400000;ds=np.unique(days);split=int(ds[max(1,int(len(ds)*.65))]*86400000)
  # Original research.fit source population: stage/state, strict witness, reference known,
  # original chronological embargo, every second eligible path BEFORE action-specific mask.
  for j in range(S):
   st=np.where(x[:,j,25]>0,2,np.where(x[:,j,24]>0,1,0));xx=G['basis'](x[:,j])
   for group in range(6):
    use=(s==group//3)&(st==group%3)&(stage[:,j]>0)&(diag[:,20]==1)&bk&(q['t'][f]<split-30000);idx=np.flatnonzero(use)[::2]
    for a in range(A):
     ii=idx[cash[idx,j,a]!=NA];n=len(ii);z=xx[ii].astype('f8');y=np.clip(cash[ii,j,a].astype('f8')-base[ii],-1000,1000);risk=(cash[ii,j,a]<=-200).astype('f8')-(base[ii]<=-200);reg=np.eye(FF)*max(8,n*.001);reg[0,0]=.01
     yield dict(family='economic',stage=j,group=group,action=a,rows=n,enabled=n>=150,x=ro(z),y=ro(y),risk=ro(risk),reg=ro(reg),fill=ro(f[ii]),split_ms=split)
  # Original micro.model: both fills known, same side/state, earlier partition,
  # every second eligible path AFTER action-specific eligibility; separate 36-D head.
  mx,rr,st=M['collect'](q,f,s,r)
  for a in range(K):
   vv,kk,_=G['grade'](q,g,f,s,rr[:,a]);
   for group in range(6):
    ii=np.flatnonzero(bk&kk&(st==group%3)&(s==group//3)&(q['t'][f]<split-30000))[::2];n=len(ii);z=mx[ii].astype('f8');y=np.clip(vv[ii]-base[ii],-100,100);reg=np.eye(MF)*max(5,n*.001);reg[0,0]=.01
    yield dict(family='micro',group=group,action=a,rows=n,enabled=n>=100,x=ro(z),y=ro(y),reg=ro(reg),fill=ro(f[ii]),split_ms=split)
 def original_calibration_inputs(self,decision_month):
  """Original later-day policy threshold inputs, using preserved next-month fitted
  heads solely for historical parity; no selection/parameter update executed."""
  if decision_month!=self.month+1 or decision_month>9:raise ValueError('original H04 calibration chronology')
  q,f,s,r,d=self.data('R99 broad');g=G['gaps'](q);base,bk,_=G['grade'](q,g,f,s,r);days=q['t'][f]//86400000;ds=np.unique(days);split=int(ds[max(1,int(len(ds)*.65))]*86400000);val=q['t'][f]>=split;ud=np.unique(days[val]);co=immutable_npz(D/f'model_{decision_month}.npz');mc=immutable_npz(D/f'micro_model_{decision_month}.npz')
  def receipt(family,name,th,mask,v,k):
   common=mask&k&bk;diff=v[common]-base[common];daily=np.array([diff[days[common]==i].sum() for i in ud]);lcb=float(daily.mean()-daily.std(ddof=1)/np.sqrt(len(daily)));added=int((mask&bk&~k).sum());return dict(family=family,policy=name,threshold=th,common=int(common.sum()),delta_cents=int(diff.sum()),added=added,lcb=lcb,days=ro(ud),daily=ro(daily),split_ms=split)
  for name,(acts,pen) in G['POL'].items():
   sc,aa=G['predict'](d[0],d[4],s,co['co'],co['risk'],co['enabled'],acts,pen)
   for th in TH:
    rq,tp,j,a=G['select'](r,d,sc,aa,th);v,k,_=G['grade'](q,g,f,s,rq,tp);yield receipt('economic',name,th,val&(j>=0),v,k)
  x,rr,st=M['collect'](q,f,s,r)
  for name,acts in M['P'].items():
   sc,aa=M['predict'](x,s,st,mc['co'],mc['enabled'],acts)
   for th in MTH:
    rq,mask=M['select'](r,rr,sc,aa,th);v,k,_=G['grade'](q,g,f,s,rq);yield receipt('micro',name,th,val&mask,v,k)
 def replay(self,origin,c,sink,anchors=None):
  q,f,s,r,d=self.data(origin,c);x,req,cash,tp,stage,diag=d;front=np.searchsorted(q['t'],q['t'][f]+30000,side='right');mature=front<c;stats=Counter();anchors=None if anchors is None else frozenset(anchors)
  def emit(family,i,event,ready,identity,features,labels,extra):
   assert int(f[i])<event<=ready<c
   stats[family]+=1
   if anchors is not None and int(f[i]) not in anchors:return
   sink(Record(family,origin,self.month,int(f[i]),int(s[i]),int(event),int(ready),ro(np.asarray(identity,'i8')),ro(np.asarray(features)),ro(np.asarray(labels)),ro(np.asarray(extra))))
  # Original hindsight execution frontier is available only after full-path witness.
  for i in np.flatnonzero(mature & (diag[:,20]==1)):
   u=int(f[i]);end=int(front[i]);emit('execution_frontier',i,end,end,[i,u,int(s[i]),end],np.empty(0,'f4'),diag[i],np.array([0,100,250,500],'i4'))
  if origin=='source':return dict(stats)
  base,bk,ee,values,known,settle=grades(q,f,s,r,req,tp);valid=mature[:,None,None] & (stage>0)[:,:,None]
  assert np.array_equal((cash!=NA)[valid.repeat(A,2)],known[valid.repeat(A,2)])
  assert np.array_equal(cash[valid.repeat(A,2)&known],values[valid.repeat(A,2)&known])
  stats['candidate_label_checks']=int(valid.sum()*A)
  econ=self.econ;fore=[];dec={'reference':(r.astype('i4'),np.full(len(f),NA,'i4'),np.full(len(f),-1,'i1'),np.full(len(f),-1,'i1'))}
  for ix,(name,(acts,pen)) in enumerate(G['POL'].items()):
   score,action=G['predict'](x,stage,s,econ['co'],econ['risk'],econ['enabled'],acts,pen);fore.append((score,action));dec[name]=G['select'](r,d,score,action,econ['threshold'][ix])
  for name,a in [('fixed_market_bracket',2),('fixed_tp_proxy',6)]:
   ok=stage[:,2]>0;dec[name]=(np.where(ok,req[:,2,a],r),np.where(ok,tp[:,2,a],NA),np.where(ok,2,-1).astype('i1'),np.where(ok,a,-1).astype('i1'))
  with np.load(D/f'decisions_{self.month}.npz',allow_pickle=False) as arch:
   for name,arrays in dec.items():
    for k,a in zip(('request','target','stage','action'),arrays):
     key=origin.replace(' ','_')+'__'+name+'__'+k;np.testing.assert_array_equal(a[mature],arch[key][:len(f)][mature]);stats['archived_economic_coordinates']+=int(mature.sum())
  # Source features/scores visible at the original observed stage. Action outcomes
  # (including missing exit and hypothetical TP) are separate later packets.
  for i,j in zip(*np.where(stage>0)):
   if anchors is not None and int(f[i]) not in anchors:continue
   u=int(f[i]);e=u+int(stage[i,j]);ident=[i,u,int(s[i]),e,j];fs=G['basis'](x[i,j]);score=np.array([p[0][i,j] for p in fore]);act=np.array([p[1][i,j] for p in fore]);emit('economic_forecast',i,e,e,ident,fs,score,act)
   if mature[i]:emit('economic_target',i,e,int(front[i]),ident,fs,np.r_[values[i,j],base[i],int(bk[i]),known[i,j],(values[i,j]<=-200)&known[i,j],int(diag[i,20])],np.r_[req[i,j],tp[i,j],settle[i,j]])
  mx,rr,st=M['collect'](q,f,s,r);mb,mk,me,mv,mknown,ms=grades(q,f,s,r,rr,None);micro=self.micro;mfore=[];mdec={'reference':r.astype('i4')}
  for ix,(name,acts) in enumerate(M['P'].items()):
   score,aa=M['predict'](mx,s,st,micro['co'],micro['enabled'],acts);mfore.append((score,aa));mdec[name]=M['select'](r,rr,score,aa,micro['threshold'][ix])[0]
  for name,a in [('fixed_250',1),('fixed_bounded500',4)]:mdec[name]=np.where(st>=0,rr[:,a],r).astype('i4')
  with np.load(D/f'micro_decisions_{self.month}.npz',allow_pickle=False) as arch:
   for name,a in mdec.items():
    np.testing.assert_array_equal(a[mature],arch[origin.replace(' ','_')+'__'+name][:len(f)][mature]);stats['archived_micro_decisions']+=int(mature.sum())
  for i in np.flatnonzero(st>=0):
   if anchors is not None and int(f[i]) not in anchors:continue
   u=int(f[i]);e=u+int(r[i]);ident=[i,u,int(s[i]),e,int(st[i])];emit('micro_forecast',i,e,e,ident,mx[i],np.array([p[0][i] for p in mfore]),np.array([p[1][i] for p in mfore]))
   if mature[i]:emit('micro_target',i,e,int(front[i]),ident,mx[i],np.r_[mv[i],mb[i],int(mk[i]),mknown[i]],np.r_[rr[i],ms[i]])
  # Friction decomposition of source reference only, not actual ledger cash.
  for i in np.flatnonzero(mature&bk):
   u=int(f[i]);e=int(ee[i]);mid=(int(q['a'][e])+int(q['b'][e])-int(q['a'][u])-int(q['b'][u]))*(1 if s[i]==0 else -1);ent=int(q['a'][u])-int(q['b'][u]);ex=int(q['a'][e])-int(q['b'][e]);assert 2*base[i]==mid-ent-ex-4
   emit('friction',i,e,int(front[i]),[i,u,int(s[i]),e],np.empty(0,'f4'),np.array([mid,ent,ex,4,base[i]],'i8'),np.empty(0,'i4'))
  return dict(stats)
