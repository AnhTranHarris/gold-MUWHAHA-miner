"""Original LN43 hazard/continuation/direct and LN44 intervention teacher adapters.
Only matured outcomes are exposed; no fit, no native execution authority.
"""
from pathlib import Path
from collections import Counter
import ast,json,tempfile,subprocess,hashlib
import numpy as np
from ln26_29_connection import W,R,predict
def original_parameters(path):
 node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=='params' for k in n.targets))
 env={};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env);return env['params']
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);K=np.dtype([('ord','<i8'),('side','<i4')]);S=18;DAY=86400000
ST=np.dtype([('x','<f4',(33,)),('mark','<i4'),('observed','<i4'),('peak','<i4'),('mae','<i4'),('age','<i4'),('remaining_best','<i4'),('ord','<i8')]);SCAN=np.dtype([('valid','<i4'),('best','<i4'),('best_age','<i4'),('mae','<i4'),('best_ord','<i8'),('s',ST,(S,)),('bmark','<i4',(4,)),('bage','<i4',(4,)),('bmae','<i4',(4,)),('bstatus','<i4',(4,)),('bord','<i8',(4,)),('entry','<f4',(20,))]);OUT=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);EVENT=np.dtype([('path','<i8'),('x','<f4',(41,)),('d05','<f4'),('d15','<f4'),('barrier','<i4')]);INTER=np.dtype([('path','<i8'),('x','<f4',(58,)),('delta','<f4'),('type','<i4'),('group','<i4')]);H=R/'LN43';I=R/'LN44';HP=original_parameters(H/'learn.py');EP=original_parameters(H/'event_fit.py');IP=original_parameters(I/'fit_intervention.py')

def invoke(exe,*args):subprocess.run([str(W/exe),*map(str,args)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def group_scan(q,keys,root):
 q.tofile(root/'q');keys.tofile(root/'k');invoke('ln43_original_teacher_scan',root/'q',root/'k',root/'scan');a=np.fromfile(root/'scan',SCAN);assert len(a)==len(keys)
 invoke('ln43_envelope_reference',root/'q',root/'k',root/'env',H/'models');e=np.fromfile(root/'env',OUT).reshape(len(keys),3)
 # Only original complete paths qualify for the fitting samplers. No partial Actual continuation target.
 valid=(a['valid']==1)&(q['t'][keys['ord']]-q['t'][keys['ord']-1]<=2000)
 ids=np.flatnonzero(valid);keys[ids].tofile(root/'eligible');e[ids].tofile(root/'base')
 invoke('ln43_event_teacher_path_tap',root/'q',root/'eligible',root/'ev');ev=np.fromfile(root/'ev',EVENT);ev['path']=ids[ev['path']]
 invoke('ln44_teacher_path_tap',root/'q',root/'eligible',root/'base',root/'inter');iv=np.fromfile(root/'inter',INTER);iv['path']=ids[iv['path']]
 return a,e,ev,iv,valid

def frozen(a):
 """Original archived signed forecasts, never an independently trained loss prior."""
 x=a['s']['x'][:,:17];o=a['s']['observed'][:,:17]/100.;flat=x.reshape(-1,33);neg=(o<=.02).ravel();p=np.empty(len(flat));
 for mask,n in [(neg,'recovery'),(~neg,'extension')]:
  if mask.any():p[mask]=predict(H/'models'/f'{n}.txt',flat[mask])
 p=p.reshape(len(a),17);xx=np.concatenate([x,p[:,:,None]],axis=2);direct={}
 for n in ('direct_economic','direct_preservation'):
  v=xx.astype('f4');layers=json.loads((H/'models'/f'{n}.json').read_text())
  for j,z in enumerate(layers):
   v=v@np.asarray(z['w'],'f4').T+np.asarray(z['b'],'f4');v=v/(1+np.exp(-np.clip(v,-60,60))) if j<len(layers)-1 else 1/(1+np.exp(-np.clip(v,-60,60)))
  direct[n]=v[:,:,0]
 return p,xx,direct

def teacher_population(q,keys,a,ev,iv,valid,books):
 t=q['t'][keys['ord']-1];f=q['t'][keys['ord']];day=t//DAY%5;emb=(t%DAY>=120000)&(f%DAY<DAY-32000);ok=valid&emb;im=(t%DAY>=300000)&(f%DAY<DAY-32000);gross=a['s']['mark']/100.;obs=a['s']['observed']/100.;remaining=a['s']['remaining_best']/100.;signed=obs<=.02;label=np.where(signed,remaining>.02,remaining>=obs+.25);orientation=1-2*(books==2);objobs=obs.copy();objrem=remaining.copy();objmark=gross.copy();best=a['best']/100.;objbest=best.copy()
 for j in np.flatnonzero((books==2)&valid):
  f0=int(keys[j]['ord']);end=int(np.searchsorted(q['t'],q['t'][f0]+30000,'right'));v=(q['b'][f0+1:end].astype('i8')-int(q['a'][f0]) if keys[j]['side']==1 else int(q['b'][f0])-q['a'][f0+1:end].astype('i8'))/100.;suffix=np.minimum.accumulate(v[::-1])[::-1];ords=a[j]['s']['ord']-f0-1;assert (ords>=0).all() and (ords<len(v)).all();objobs[j]=.02-obs[j];objrem[j]=.02-suffix[ords];objmark[j]=.02-gross[j];objbest[j]=.02-v.min()
 oriented_recovery=np.where(books[:,None]==2,objobs<=0,signed);oriented_label=np.where(books[:,None]==2,np.where(oriented_recovery,objrem>0,objrem>=objobs+.25),label)
 return dict(keys=keys,a=a,ev=ev,iv=iv,day=day,emb=emb,valid=valid,ok=ok,inter_ok=valid&im,books=books,orientation=orientation,gross=gross,obs=obs,signed_recovery=signed,signed_label=label,objective_recovery=oriented_recovery,objective_label=oriented_label,objective_mark=objmark,objective_best=objbest,best=best)

def hazard_arguments(d,indices,objective=False,fit_only=True):
 idx=np.asarray(indices,'i8');idx=idx[d['ok'][idx] & ((d['day'][idx]==2) if fit_only else True)];rng=np.random.default_rng(4301);parts=[]
 for j in range(17):
  ii=rng.choice(idx,min(14000,len(idx)),replace=False);parts.append((d['a']['s']['x'][ii,j],d['objective_label' if objective else 'signed_label'][ii,j],d['objective_recovery' if objective else 'signed_recovery'][ii,j]))
 x,y,z=(np.concatenate([p[k] for p in parts]) for k in range(3));return {n:dict(x=x[m],y=y[m].astype('i1'),params=dict(HP,objective='binary'),rounds=50,fit_allowed=False) for n,m in [('recovery',z),('extension',~z)]}

def utility(mark,risk,deep):return mark-risk*np.maximum(-mark,0)-deep*np.maximum(-mark-2,0)
def backward_reference(d,idx):
 # Original backward recurrence on existing archived signed bank, exact fold cross-fit masks.
 # Outputs diagnostic source-reference argument packets only.
 idx=np.asarray(idx,'i8');idx=idx[d['ok'][idx]];a=d['a'][idx];p,x,mlp=frozen(a);jobs={};counts={};rng=np.random.default_rng(4301)
 # Advance identical hazard cap RNG before source backward stages.
 hi=idx[d['day'][idx]==2]
 for j in range(17):rng.choice(hi,min(14000,len(hi)),replace=False)
 for n,(risk,deep) in [('economic',(0.,0.)),('survival',(.35,.25))]:
  u=utility(d['gross'][idx],risk,deep);future=u[:,-1].copy()
  for j in range(16,-1,-1):
   tar=np.clip(future-u[:,j],-10,10);pred=[]
   for k,day in enumerate((3,4)):
    ii=np.flatnonzero(d['day'][idx]==day)
    if len(ii)>65000:ii=rng.choice(ii,65000,replace=False)
    jobs[n,j,k]=dict(x=x[ii,j],y=tar[ii],params=dict(HP,objective='regression'),rounds=26,fit_allowed=False,reference_only=True)
    pred.append(predict(H/'models'/f'{n}_{j}_{k}.txt',x[:,j]))
   z=(pred[0]+pred[1])*.5;z[d['day'][idx]==3]=pred[1][d['day'][idx]==3];z[d['day'][idx]==4]=pred[0][d['day'][idx]==4];future=np.where(z>0,future,u[:,j])
 return jobs,mlp

def direct_args(d,idx,prob,objective):
 idx=np.asarray(idx,'i8');assert prob.shape==(len(idx),17);keep=d['ok'][idx]&(d['day'][idx]>=2);idx=idx[keep];x=np.concatenate([d['a']['s']['x'][idx,:17],prob[keep,:,None]],axis=-1);v=d['objective_mark'][idx] if objective else d['gross'][idx];reward=v.copy();loss=d['books'][idx]==2 if objective else np.zeros(len(idx),bool);reward[~loss]-=.02;oracle=d['objective_best'][idx] if objective else d['best'][idx];out={}
 for n in ('direct_economic','direct_preservation'):
  u=reward if n=='direct_economic' else reward-.18*np.maximum(-reward-1,0)+.18*np.where(oracle[:,None]>0,np.maximum(reward,0),0);out[n]=dict(x=x,reward=np.clip(u,-10,10),weight=np.ones(len(x),'f4'),widths=(34,48,24,1),epochs=5,optimizer='AdamW',lr=.0015,weight_decay=.005,fit_allowed=False)
 return out

def event_args(d,idx,objective=False):
 e=d['ev'];ok=np.isin(e['path'],idx)&d['ok'][e['path']]&(d['day'][e['path']]>=2);e=e[ok];s=d['orientation'][e['path']] if objective else np.ones(len(e));return {n:dict(x=e['x'][m],y=np.clip(y[m],-5,5),params=dict(EP,objective=obj),rounds=48,fit_allowed=False) for n,y,m,obj in [('short',e['d05']*s,np.ones(len(e),bool),'regression'),('long',e['d15']*s,np.ones(len(e),bool),'regression'),('barrier',(e['barrier']*s==1).astype('i4'),e['barrier']!=0,'binary')]}
def intervention_args(d,idx,objective=False):
 e=d['iv'];ok=np.isin(e['path'],idx)&d['inter_ok'][e['path']]&(e['group']>=2);e=e[ok];s=d['orientation'][e['path']] if objective else np.ones(len(e));return {n:dict(x=e['x'][e['type']==j],y=np.clip((e['delta']*s)[e['type']==j],-8,8),params=IP,rounds=48,fit_allowed=False) for j,n in enumerate(('early','late'))}

class LN4344TeacherReceiver:
 def __init__(self,front):self.front=front;self.q=front.q;self.lanes={}
 def connect(self):
  q=self.q;t=q['t'];n=len(self.front.records);keys=np.empty(n,K);ends=np.empty(n,'i8');books=np.empty(n,'i4');ready=np.empty(n,'i8')
  for j,m in enumerate(self.front.records):
   f,e,r,b,s=map(int,(m['fill'],m['exit'],m['ready'],m['book'],m['side']));keys[j]=(f,1 if s==0 else -1);books[j]=b;ready[j]=r;ends[j]=e if b==0 and f<e<r else f if b==0 else r
  a=np.zeros(n,SCAN);envelopes=np.zeros((n,3),OUT);valid=np.zeros(n,bool);ev=[];iv=[]
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)
   for end in np.unique(ends):
    ids=np.flatnonzero(ends==end);z,e,h,i,v=group_scan(q[:end+1],keys[ids],root);a[ids]=z;envelopes[ids]=e;valid[ids]=v;h['path']=ids[h['path']];i['path']=ids[i['path']];ev.append(h);iv.append(i)
  d=teacher_population(q,keys,a,np.concatenate(ev),np.concatenate(iv),valid,books);self.d=d;self.envelopes=envelopes;self.ready=t[ready];self.ends=ends;self.frozen_p=np.full((n,17),np.nan);self.direct_reference={};ix=np.flatnonzero(valid)
  if len(ix):self.frozen_p[ix],_,self.direct_reference=frozen(a[ix]);self.direct_reference_indices=ix
  c=Counter();by=Counter();last=int(t[-1])+1
  for lane in self.front.lane_map:
   key=ast.literal_eval(lane['key']);ids=np.asarray(lane['paths'],'i8');self.lanes[key]=(lane['teacher'],ids);k=self.read(key,last);c['complete_paths']+=int(d['valid'][k].sum());c['event_deliveries']+=int(np.isin(d['ev']['path'],k).sum());c['early_deliveries']+=int((np.isin(d['iv']['path'],k)&(d['iv']['type']==0)).sum());c['late_deliveries']+=int((np.isin(d['iv']['path'],k)&(d['iv']['type']==1)).sum());by[lane['teacher'][0]]+=int(d['valid'][k].sum());assert len(self.read(key,int(t[0])))==0
   # Every recipient has separate maturity-filtered source-book contracts; no fitting.
   jobs=self.inputs(key,last);c['deferred_independent_contracts']+=len(jobs['hazard'])+len(jobs['event'])+len(jobs['intervention'])+68+2
  return dict(c,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),unique_complete_by_book={str(b):int((valid&(books==b)).sum()) for b in range(3)},routed_complete_by_book=dict(by),native_fit_day_paths=int((d['ok']&(d['day']>=2)).sum()),native_event_unique=len(d['ev']),native_intervention_unique=len(d['iv']),frozen_direct_reference_predictions=int(sum(v.size for v in self.direct_reference.values())),fit_called=False,authority_changed=False)
 def read(self,key,cutoff):
  ids=self.lanes[key][1];return ids[self.ready[ids]<cutoff]
 def inputs(self,key,cutoff):
  ids=self.read(key,cutoff);d=self.d;return dict(hazard=hazard_arguments(d,ids,True),event=event_args(d,ids,True),intervention=intervention_args(d,ids,True),backward=dict(indices=ids,requires_independent_prior=True,requires_cross_fitted_downstream_reward=True,stage_count=17,folds=(3,4),heads=('economic','survival'),fit_allowed=False),direct=dict(indices=ids,requires_independent_prior=True,fit_allowed=False))
 def dependent_inputs(self,key,cutoff,prior,stage,utility_name,fold):
  # Strict earlier independent hazard forecasts and cross-fitted downstream value required.
  ids=self.read(key,cutoff);d=self.d;assert prior['recipient']==key and prior['trained_through_ms']<int(self.q['t'][d['keys']['ord'][ids]-1].min()) if len(ids) else False
  assert prior['independent'] and np.array_equal(prior['indices'],ids) and 0<=stage<17 and fold in (3,4)
  p=np.asarray(prior['prob']);future=np.asarray(prior['downstream_reward']);assert p.shape==(len(ids),17) and future.shape==(len(ids),) and np.isfinite(p).all() and np.isfinite(future).all()
  u=utility(d['objective_mark'][ids],*({'economic':(0.,0.),'survival':(.35,.25)}[utility_name]));mask=d['ok'][ids]&(d['day'][ids]==fold);x=np.column_stack([d['a']['s']['x'][ids,stage],p[:,stage]]);return dict(x=x[mask],y=np.clip(future-u[:,stage],-10,10)[mask],params=dict(HP,objective='regression'),rounds=26,fit_allowed=False)
 def dependent_direct(self,key,cutoff,prior):
  ids=self.read(key,cutoff);assert len(ids) and prior['recipient']==key and prior['independent'] and np.array_equal(prior['indices'],ids) and prior['trained_through_ms']<int(self.q['t'][self.d['keys']['ord'][ids]-1].min());return direct_args(self.d,ids,np.asarray(prior['prob']),True)

def source_sample(path):
 """Bounded original LN41/LN42 source-reference sample, not full population or native book teachers."""
 import pandas as pd
 q=np.memmap(path,Q,'r');pin=json.loads((R/'LN43/source_receipt.json').read_text());# original full monthly pin is in the existing R1 exact provenance
 expected=json.loads((W/'original_ln/original/LN04_LN12_R1/provenance.json').read_text())['months']['2']['extracted_binary_sha256'];assert hashlib.file_digest(Path(path).open('rb'),'sha256').hexdigest()==expected
 arrays=[pd.read_csv(R/'LN41/results/clean_1.0_02.csv.gz'),pd.read_csv(R/'LN42/results/early100_02.csv.gz')]
 for z in arrays:
  f=z.fill_quote_ordinal.to_numpy();assert np.array_equal(q['t'][f],z.fill_time_msc) and np.array_equal(q['t'][f-1],z.decision_time_msc)
 full=np.unique(np.concatenate([z.fill_quote_ordinal.to_numpy() for z in arrays]));t=q['t'][full-1];f=q['t'][full];good=(f-t<=2000)&(t%DAY>=300000)&(f%DAY<DAY-32000);rng=np.random.default_rng(4445);selected=[]
 for g in range(5):
  a=full[good&(t//DAY%5==g)];selected.extend(rng.choice(a,min(16,len(a)),replace=False))
 selected=np.sort(selected);keys=np.empty(2*len(selected),K);keys['ord']=np.repeat(selected,2);keys['side']=np.tile([-1,1],len(selected));
 with tempfile.TemporaryDirectory() as td:a,e,ev,iv,v=group_scan(q,keys,Path(td))
 d=teacher_population(q,keys,a,ev,iv,v,np.zeros(len(keys),'i4'));idx=np.arange(len(keys));h=hazard_arguments(d,idx);b,mlp=backward_reference(d,idx);valid=np.flatnonzero(d['ok']);p,_,_=frozen(a[valid]);direct=direct_args(d,valid,p,False);evj=event_args(d,idx);ij=intervention_args(d,idx)
 return dict(source_full_union_anchors=len(full),bounded_sample_anchors=len(selected),sample_complete_paths=int(v.sum()),fold_counts={str(g):int((d['ok']&(d['day']==g)).sum()) for g in range(5)},hazard_rows={n:len(x['y']) for n,x in h.items()},backward_bindings=len(b),backward_nonempty_bindings=sum(bool(len(x['y'])) for x in b.values()),direct_teacher_paths={n:len(x['x']) for n,x in direct.items()},event_fit_rows={n:len(x['y']) for n,x in evj.items()},intervention_fit_rows={n:len(x['y']) for n,x in ij.items()},source_only=True,complete_population=False,fit_called=False)
