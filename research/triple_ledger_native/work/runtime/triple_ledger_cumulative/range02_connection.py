"""Original RANGE02 conversion and progression receiver; no fit, no authority."""
import ctypes as C,json,inspect,textwrap,types
from collections import Counter
import numpy as np,joblib,lightgbm as lgb
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from range01_native_connection import W,D as D1,L as L1,R as R1,TARGETS,packet,merge,ptr,gaps
from h04_pretraining import original_defs
from hft02_03_connection import DeferredCall
D=D1.parent/'HFT_RANGE02';P=C.c_void_p;I=C.c_int
L=C.CDLL(str(W/'range02_events.so'));L.scan.argtypes=[P,I,P,P,P,I,P,P]
LL=C.CDLL(str(W/'range02_loss_events.so'));LL.scan.argtypes=L.scan.argtypes
CL=C.CDLL(str(W/'range02_local.so'));CL.rolling.argtypes=[P,P,P,P,P,P,I,I,I,P,I,P]
R=types.SimpleNamespace(L=L1,DIMS=82,TARGETS=TARGETS,ptr=ptr)
N=original_defs(D/'research.py',('ev','history','reg','teacher','teach','design','fit','pred','choose'),('A','K','MODES','KINDS','TH'),dict(np=np,L=L,R=R,lgb=lgb,ptr=ptr))
O=original_defs(D/'local.py',('groups','label','prior','rolling','teacherprior','state','ridgefit','predict','select'),('WIN','W','NAMES'),dict(np=np,K=7,A=N['A'],CL=CL,ptr=ptr,StandardScaler=StandardScaler,Ridge=Ridge))
F=original_defs(D/'progress.py',('design2','data_action','fit2','forecasts2','decide2','evalnom'),('MENU','LEVEL','CAND','DOUT','MODES','KIND','TH'),dict(np=np,R=R,A=N['A'],K=7,StandardScaler=StandardScaler,Ridge=Ridge))
def patch(env,name,old,new):
 src=textwrap.dedent(inspect.getsource(env[name]));assert old in src,(name,old);exec(compile(src.replace(old,new),env[name].__code__.co_filename+':recipient-boundary','exec'),env)
patch(N,'history',"t=z['ts'][p]+30000", "t=z['mat'][p]")
patch(N,'teach',"u=p['side']==side;o[u]=", "u=p['side']==side\n  if not u.any():continue\n  o[u]=")
patch(N,'pred',"u=p['side']==s;o[u]=", "u=p['side']==s\n  if not u.any():continue\n  o[u]=")
patch(O,'rolling',"z['ts'][p['i']]+30000", "z['mat'][p['i']]")
patch(O,'predict',"u=p['side']==s;sc,m=", "u=p['side']==s\n    if not u.any():continue\n    sc,m=")
patch(F,'forecasts2',"i=np.flatnonzero((p['side']==s)&(p['j']==j));P", "i=np.flatnonzero((p['side']==s)&(p['j']==j))\n   if not len(i):continue\n   P")
# Independent specialist lanes are intentionally one-sided. Preserve the original
# learner arithmetic, but leave an absent side as an explicit missing model.
patch(N,'fit',"u=mask&ok&(p['side']==s);xx=", "u=mask&ok&(p['side']==s)\n  if not u.any():models.append(None);continue\n  xx=")
patch(O,'ridgefit',"u=ok&(p['side']==s);sc=", "u=ok&(p['side']==s)\n   if not u.any():models[name].append(None);continue\n   sc=")

def event_packet(q,path,z,loss=False):
 r=path['record'];b=int(r['book']);f=int(r['fill']);ex=int(r['exit']);ready=int(r['ready']);end=(ex+1 if path['valid'] else f+1) if b==0 else ready+1;t=q[:end];g=gaps(t)
 base_req=int(z['req'][0,0,0]);last=base_req-1 if base_req>=0 else np.searchsorted(t['t'],int(t['t'][f])+26500)-1
 ff=z['f'];ss=z['s'];en=np.array([min(last,end-1)],'i4');at=np.full((1,7),-1,'i4');x=np.zeros((1,7,24),'f4');lib=LL if loss else L
 lib.scan(ptr(t),len(t),ptr(ff),ptr(ss),ptr(en),1,ptr(at),ptr(x));i,j=np.where(at>=0);a=at[i,j];n=len(a);anc=np.column_stack([a,np.full(n,-1,'i4')]).astype('i4');xx=np.zeros((n,2,82),'f4');fs=np.repeat(ff,n);si=np.repeat(ss,n)
 if n:L1.features(ptr(t),len(t),ptr(fs),ptr(si),ptr(anc),n,ptr(xx))
 v,k,_,_=R1['grade'](t,g,fs,si,a);k &= path['valid'];bk=z['k'][i,0,0];base=z['y'][i,0,0];k &= bk if b==0 else True
 if loss:v=-v
 return dict(i=i.astype('i4'),j=j,a=a,x=np.column_stack([x[i,j],xx[:,0]]),v=v,k=k,base=base,bk=bk,ts=t['t'][a],side=si)
def source_state(p,z,prior):
    # Original state() uses exactly these frozen prior tables; native rolling
    # statistics retain the observed maturity clock. No prior is fitted here.
    env=dict(O,prior=lambda _p,_cut:(prior['cp'],prior['fp']),teacherprior=lambda _p,_cut:prior['tp'])
    fun=types.FunctionType(O['state'].__code__,env)
    prior_cut=np.zeros((1,106),'f4');prior_cut[0,48]=prior['cut']
    return fun(p,z,{'x':prior_cut})
def concat_events(ps):return {k:np.concatenate([p[k]+j if k=='i' else p[k] for j,p in enumerate(ps)]) for k in ps[0]}
class Range02Receiver:
 def __init__(self,seq):self.seq=seq;self.q=seq.q;self.month=seq.month;self.lanes={};self.cache={}
 def connect(self):
  m=self.month;stats=Counter();bank=D/f'model_{m}.joblib';nb=joblib.load(bank) if bank.exists() else None;lb=D/f'local_models_{m}.joblib';lb=joblib.load(lb) if lb.exists() else None;pb=D/f'progress_models_{m}.joblib';pb=joblib.load(pb) if pb.exists() else None
  lg=json.loads((D/f'local_done_{m}.json').read_text())['gates'];pg=json.loads((D/f'progress_done_{m}.json').read_text())['gates'];prior=None
  if m==2 and (W/'range02_original_january_prior.npz').exists():
   with np.load(W/'range02_original_january_prior.npz',allow_pickle=False) as a:prior={k:a[k] for k in a.files}
  tag='source_prior_' if prior is not None else 'cold_prior_'
  for key,lane in self.seq.lanes.items():
   paths=sorted(lane['paths'],key=lambda p:(p['record']['fill'],p['record']['identity']));b,s=lane['teacher'];a=[];o=[];ep=[];eo=[]
   for path in paths:
    ident=tuple(path['record']['identity'])
    if ident not in self.cache:
     z=packet(self.q,path,self.seq.reference_exits);obj=packet(self.q,path,self.seq.reference_exits,True) if b==2 else z;pe=event_packet(self.q,path,z);po=event_packet(self.q,path,obj,True) if b==2 else pe;self.cache[ident]=(z,obj,pe,po)
    z,obj,pe,po=self.cache[ident];a.append(z);o.append(obj);ep.append(pe);eo.append(po)
   if not a:continue
   z=merge(a);obj=merge(o);assert np.all(np.diff(z['mat'])>=0);p=concat_events(ep);po=concat_events(eo);p['h']=N['history'](z,p['ts'],p['side']);po['h']=N['history'](obj,po['ts'],po['side']);requests={'strict':z['req'][:,0,0]};calls=[];outputs={};native_state=None;n=len(p['i'])
   if n:
    if nb:
     ms,models,gate=nb;te=N['teach'](p,ms)
     for mode in N['MODES']:
      pred=N['pred'](p,mode,te,models[mode]);outputs[mode]=pred
      for kind in N['KINDS']:requests[mode+'_'+kind]=N['choose'](p,z,pred,gate[mode+'_'+kind],kind)[0]
    X,cm,fm,te,_,_=source_state(p,z,prior) if prior is not None else O['state'](p,z,None);ls=O['predict'](p,X,cm,fm,te,lb)
    for name,val in ls.items():
     kind,th=lg.get(name,(0,1e6));requests[tag+name]=O['select'](p,z,val,th,kind)[0]
     if name in O['NAMES'][:3]:requests[tag+name+'_fixed']=O['select'](p,z,val,.10,0)[0]
    if pb:
     pp=F['forecasts2'](p,X,te,pb)
     for mode,v in pp.items():
      for kind in F['KIND']:requests[tag+'progress_'+mode+'_'+kind]=F['decide2'](p,z,v,kind,pg[mode+'_'+kind])[0]
   if len(po['i']):
    Xo,cmo,fmo,teo,support_c,support_f=O['state'](po,obj,None);native_state=dict(features=Xo,coarse=cmo,context=fmo,support_coarse=support_c,support_fine=support_f,prior_role='original-no-prior-fallback');valid=(po['k']&po['bk']).all(1);cutoff=int(self.q['t'][-1])+1;mask=(obj['mat'][po['i']]<cutoff)&valid
    if mask.any():
     calls.append(DeferredCall.bind(N['fit'],po,'native',None,mask));calls.append(DeferredCall.bind(N['fit'],po,'history',None,mask));calls.append(DeferredCall.bind(O['prior'],{k:v[mask] for k,v in po.items()},float(.1)));calls.append(DeferredCall.bind(O['ridgefit'],{k:v[mask] for k,v in po.items()},Xo[mask],teo[mask],prior_role='cold-start-interface-no-positive-prior'));calls.append(DeferredCall.bind(F['fit2'],po,obj,Xo,teo,mask,prior_role='cold-start-interface-no-positive-prior'))
   if m==1:
    # Original January warmup abstains for all learned and fixed challenger policies.
    requests.update({f'{mode}_{kind}':requests['strict'].copy() for mode in N['MODES'] for kind in N['KINDS']})
    requests.update({tag+k:requests['strict'].copy() for k in O['NAMES']+[a+'_fixed' for a in O['NAMES'][:3]]})
    requests.update({tag+'progress_'+mode+'_'+kind:requests['strict'].copy() for mode in F['MODES'] for kind in F['KIND']})
    requests={k:requests['strict'].copy() for k in requests}
   self.lanes[key]=dict(teacher=(b,s),signed=p,objective=po,requests=requests,forecasts=outputs,native_state=native_state,deferred=calls)
   stats.update(paths=len(paths),events=n,objective_events=len(po['i']),known_signed=int(p['k'].sum()),known_objective=int(po['k'].sum()),frozen_requests=sum(len(v) for v in requests.values()),deferred_bindings=len(calls),nonlinear_interfaces=len(outputs))
  return dict(stats,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),fit_called=False,authority_changed=False,original_source_prior_available=prior is not None,independent_recipient_prior_available=False,reference_only=True)
