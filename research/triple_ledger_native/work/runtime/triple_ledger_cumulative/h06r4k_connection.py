"""Additive 4K paired memory and original frozen policies; no fitting."""
from collections import Counter,defaultdict
from types import MappingProxyType,SimpleNamespace
from inspect import signature
import json,zipfile
import numpy as np
from h06r4hi_connection import W,A,LAT,ro,gaps,endpoint,scalar,labels,sha,original_defs
from h06r4j_pretraining import O as J,S
MODES=('market','actual_paired','ledger_paired');ROLES=('profit','loss')
SCRATCH=W.parent/'k_l_m_original'
for suffix in ('K','L','M'):
 path=next((W/'original_h06r_cycle4n').glob(f'*4{suffix}_*.zip'))
 if not (SCRATCH/f'H06R4{suffix}'/'run.py').exists():
  with zipfile.ZipFile(path) as z:z.extractall(SCRATCH)
D=SCRATCH/'H06R4K';h4=SimpleNamespace(**A)
K=original_defs(D/'run.py',('book','memory','basis','train','predict','decide'),(),dict(np=np,h4=h4))
def frozen(month):
 pins=json.loads((D/f'complete_{month}.json').read_text());m=f'models_{month}.npz';g=f'gates_{month}.json'
 for n in (m,g):assert sha(D/n)==pins[n],n
 with np.load(D/m,allow_pickle=False) as z:co={mode:{int(k.rsplit('_',1)[1]):ro(z[k]) for k in z.files if k.startswith(mode+'_')} for mode in MODES}
 return co,json.loads((D/g).read_text())
def source_book(q,month):
 f,s,e=S['ledger'](month,q);return K['book'](q,f,s,J['compare'](q,gaps(q),f,s,None,e))
def paired_books(q,packets):
 books=[[],[],[]];actual={p['identity'][0]:p for p in packets if p['book']==0}
 for p in packets:
  i,b,s=p['identity'];f=p['fill'];ex=endpoint(p)
  if ex<=f+1:continue
  front=int(np.searchsorted(q['t'],q['t'][f]+30000,side='right'))
  if front>=len(q) or front<=f+2 or np.any(np.diff(q['t'][f:front+1])>2000):continue
  a=q['b'][f+2:front].astype('i8')-int(q['a'][f])-2;c=int(q['b'][f])-q['a'][f+2:front].astype('i8')-2;v=c if s else a;other=a if s else c
  a0=actual.get(i)
  if a0 is None or a0['side']!=s:continue
  sign=-1 if b==2 else 1;ref=sign*int(a0['observed_signed_cash']);target=int((sign*v).max());opp=int((sign*other).max());corr=target>0 and target>ref
  ready=max(int(q['t'][p['ready']]),int(q['t'][f])+32000)
  books[b].append([ready,s,ref,corr,target-ref if corr else 0,target if corr else 0,target<=0,target<=0 and opp>0])
 return [ro(np.array(v,'i8').reshape(-1,8)) for v in books]
class PairedReceiver:
 def __init__(self,parent,live,states,month,events):
  self.parent,self.live,self.states,self.month=parent,live,states,month;self.q=parent.q[:parent.cutoff];self.gap=gaps(self.q);self.cutoff=parent.cutoff
  self.books=paired_books(self.q,[p for p in parent.cache.values() if p is not None]);self.original_source=source_book(live.source.q,month);self.models,self.gates=frozen(month);self.cache={};self.lanes={};self.stats=Counter();self.by_path=defaultdict(list)
  for k,e in events.events.items():
   if e['flags']&1:self.by_path[k[:2]].append((k,e))
  for p in parent.cache.values():
   if p is not None:self.cache[p['identity']]=self.block(p)
 def block(self,p):
  q=self.q;f=p['fill'];ready=p['ready'];trade,b,s=p['identity'];end=endpoint(p);r=scalar(p['requests']['reference']);tt=np.array([q['t'][f]],'i8');ss=np.array([s],'i1');ff=np.array([f],'i4');_,_,entry=self.live.clock_fills[trade]
  actual=K['memory'](self.books[0],tt,ss);source=K['memory'](self.books[b],tt,ss);reference_source=K['memory'](self.original_source,tt,ss)
  ev=[]
  for k,e in sorted(self.by_path[trade,s],key=lambda x:x[0][2]):
   j=k[2];off=j-f
   if j>=ready or j>end or (r>0 and off>=r):continue
   if b==0 and (e['actual']!=s or not e['actual_open']):continue
   ev.append((off,e))
  req=np.array([off for off,e in ev],'i4');g=np.array([e['g'] for off,e in ev],'i1');x=np.asarray([e['x'] for off,e in ev],'f4').reshape(-1,40)
  bound=min(ready,end+1) if end>=f else f+1;_,joint,signed,known=labels(q[:bound],self.gap[:bound],p,req,end)
  cash=np.asarray(p['grades']['reference']['cash']).reshape(3);v=signed+cash[None,:];damage=(cash[None,:]>0)&(v<=0)&known
  yh=(signed-25*damage).min(1).clip(-1500,1500).astype('f4');yl=(signed-100*damage).min(1).clip(-1500,1500).astype('f4')
  z=dict(f=ff,s=ss,r=np.array([r],'i4'),times=tt,entry=entry[s:s+1],actual=actual,source=source,i=np.zeros(len(req),'i4'),x=x,g=g,o=req,y_h=np.where(joint,yh,0),y_l=np.where(joint,yl,0),joint=joint,delta=np.where(joint,signed.min(1),0),damage=damage.any(1))
  return dict(identity=p['identity'],ready=ready,book=b,side=s,packet=p,data={k:ro(v) for k,v in z.items()},signed=signed,known=known,destructive=ro(np.where(joint,(-signed).min(1),0)),reference_source=ro(reference_source))
 def aggregate(self,ps):
  z={k:ro(np.concatenate([p['data'][k] for p in ps])) for k in ps[0]['data']};z['i']=ro(np.concatenate([np.full(len(p['data']['i']),i,'i4') for i,p in enumerate(ps)]));return z
 def consume(self):
  for key,state in self.states.items():
   lane,origin=key;t=tuple(state.identity.teacher);ps=[self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,self.cutoff) if p['identity'] in self.cache];assert all((p['book'],p['side'])==t for p in ps)
   if not ps:continue
   z=self.aggregate(ps);pred={};requests={};features={};fit={}
   fit_data=dict(z)
   if t[0]==2:
    d=np.concatenate([p['destructive'] for p in ps]);fit_data.update(y_h=ro(np.clip(d-25*z['damage'],-1500,1500).astype('f4')),y_l=ro(np.clip(d-100*z['damage'],-1500,1500).astype('f4')))
   # Frozen weights are reference-only; native Loss fit has separate severity targets.
   reference_data=dict(z,source=ro(np.concatenate([p['reference_source'] for p in ps])))
   for mode in MODES:
    features[mode]=ro(K['basis'](z,np.arange(len(z['i'])),mode));pred[mode]=ro(K['predict'](reference_data,mode,self.models[mode]));fit[mode]=K['train']
    for role in ROLES:
     name=mode+'_'+role;requests[name+'_shadow']=ro(K['decide'](z,pred[mode],0,role));requests[name+'_gated']=ro(K['decide'](z,pred[mode],self.gates.get(name),role))
    a,b=requests[mode+'_profit_gated'],requests[mode+'_loss_gated'];r=z['r'];requests[mode+'_cooperative']=ro(np.where(a==r,b,np.where(b==r,a,np.minimum(a,b))))
   self.lanes[key]=MappingProxyType(dict(teacher=t,data=MappingProxyType(z),fit_data=MappingProxyType(fit_data),paths=tuple(ps),features=MappingProxyType(features),predictions=MappingProxyType(pred),requests=MappingProxyType(requests),fit_functions=MappingProxyType(fit),reference_only=True,prior_native_available=False))
   self.stats.update(paths=len(ps),events=len(z['i']),known=int(z['joint'].sum()),nonempty=int(bool(len(z['i']))),policy_interfaces=9,reference_requests=sum(len(v) for v in requests.values()))
  result=dict(self.stats,recipient_origins=len(self.lanes),lanes=len({k[0] for k in self.lanes}),paired_book_rows=[len(x) for x in self.books],source_rows=len(self.original_source),fit_called=False,authority_changed=False)
  if result['recipient_origins']==54 and result['events']>0:self.export_witness()
  return result
 def export_witness(self):
  # Plain arrays + JSON, never pickle; reusable settled-native input for subsequent connections.
  root=W.parent/'tl_klm_witness';root.mkdir(exist_ok=True);arrays={};records=[];idx={}
  for j,p in enumerate(self.cache.values()):
   idx[p['identity']]=j;packet=p['packet'];rec=dict(identity=list(p['identity']),ready=p['ready'],book=p['book'],side=p['side'],fill=packet['fill'],exit=endpoint(packet),cash=packet['observed_signed_cash']);records.append(rec)
   for k,v in p['data'].items():arrays[f'{j}_data_{k}']=v
   for k in ('signed','known','destructive','reference_source'):arrays[f'{j}_{k}']=p[k]
   for k,v in packet['grades']['reference'].items():arrays[f'{j}_ref_{k}']=v
  lanes=[dict(key=repr(key),teacher=list(value['teacher']),paths=[idx[p['identity']] for p in value['paths']]) for key,value in self.lanes.items()]
  np.savez_compressed(root/'native_arrays.npz',**arrays);(root/'native_routes.json').write_text(json.dumps(dict(month=self.month,cutoff=self.cutoff,records=records,lanes=lanes),indent=2))
 def fold(self,key,early,split):
  z=self.lanes[key]['fit_data'];t=z['times'];mask=(t>=early)&(t+32000<split);assert early<split
  return {m:signature(K['train']).bind(z,ro(mask),m) for m in MODES}
 def fit(self,*a,**k):raise PermissionError('4K fitting disabled')
