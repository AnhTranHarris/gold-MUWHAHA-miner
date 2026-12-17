"""Original 4L adverse trajectory and 4M structural atlas recipients.
Use 4K matured native event packets, independent signed book targets, frozen references only.
"""
import ctypes as C,json
from collections import Counter
from types import SimpleNamespace,MappingProxyType
from inspect import signature
import numpy as np
from h06r4k_connection import K,MODES as KM,SCRATCH,W,ro,sha,original_defs,labels,endpoint,scalar
from h06r4c_pretraining import H,ptr,lib as grid,scan as gridscan
from h06r4hi_connection import A
from h06r4u_pretraining import f4 as F4
P=C.c_void_p;I=C.c_int;LD=SCRATCH/'H06R4L';MD=SCRATCH/'H06R4M';NA=-1000000000
LM=('direct','mixture','ledger_mixture');MM=('coarse','structural','recovery_veto');AGES=[1000,3000,5000,8000,12000,18000,24000]
LL=C.CDLL(str(W/'h06r4l_original_atri.so'));LL.atri.argtypes=[P,I,P,P,P,I,I,P,P,P,I];LL.atri.restype=None
ML=C.CDLL(str(W/'h06r4m_original_structure.so'));ML.scan.argtypes=[P,I,P,P,I,P,I];ML.scan.restype=None
hh=SimpleNamespace(**dict(A,f4=F4,CF=None,L=None,ptr=ptr));L=original_defs(LD/'run.py',('extract','teacher_data','basis','train_teacher','fit','pred','decision'),(),dict(np=np,hh=hh,F=24,S=64,lib=LL,grid=grid,ptr=ptr));M=original_defs(MD/'run.py',('scan','agg','estimates','request'),(),dict(np=np,lib=ML,ptr=ptr,A=7,F=9,NA=NA,SIZE=1008))
def bank(d,month):
 pins=json.loads((d/f'complete_{month}.json').read_text());m=f'models_{month}.npz';g=f'gates_{month}.json'
 for n in (m,g):assert sha(d/n)==pins[n],n
 with np.load(d/m,allow_pickle=False) as z:b={k:ro(z[k]) for k in z.files}
 return b,json.loads((d/g).read_text())
def aggregate(ps,name):
 z={k:ro(np.concatenate([p[name][k] for p in ps])) for k in ps[0][name]};z['i']=ro(np.concatenate([np.full(len(p[name]['i']),i,'i4') for i,p in enumerate(ps)]));return z
class AdverseReceiver:
 def __init__(self,parent):
  self.parent=parent;self.q=parent.q;self.month=parent.month;self.cache={};self.lanes={};self.stats=Counter();b,self.gates=bank(LD,self.month);self.tc=b.pop('teacher');self.models={m:{} for m in LM}
  for mode in LM:
   for group in (0,1,3,4):
    ws=[b[f'{mode}_{group}_{i}'] for i in range(1 if mode=='direct' else 4) if f'{mode}_{group}_{i}' in b]
    if ws:self.models[mode][group]=ws
  for ident,p in parent.cache.items():self.cache[ident]=self.block(p)
 def block(self,p):
  z=p['data'];q=self.q;f=int(z['f'][0]);end=endpoint(p['packet']);ready=p['ready'];bound=min(ready,end+1) if end>=f else f+1;off=np.ascontiguousarray(z['o'][None,:],'i4');n=off.size
  a=np.zeros((1,n,24),'f4');haz=np.full((1,n),-1,'i1');best=np.full((1,n),NA,'i4')
  if n:LL.atri(ptr(q[:bound]),bound,ptr(z['f']),ptr(z['s']),ptr(off),1,n,ptr(a),ptr(haz),ptr(best),1)
  # Actual path observations stop at settlement; virtual teacher paths use their own endpoint.
  r=dict(z,a=ro(a[0]),haz=ro(haz[0]),best=ro(best[0]));assert np.isfinite(a).all();return dict(p,L=r)
 def consume(self):
  for key,kl in self.parent.lanes.items():
   teacher=kl['teacher'];ps=[self.cache[p['identity']] for p in kl['paths']];z=aggregate(ps,'L');fit=dict(z)
   if teacher[0]==2:fit['delta']=ro(np.concatenate([p['destructive'] for p in ps]).astype('f4'))
   # Native own/peer teacher labels remain distinct from historical frozen teacher coefficients.
   t=dict(a=z['a'],g=z['g'],y=z['haz'],times=z['times'][z['i']],p=z['best']);keep=(t['g']%3!=2)&(t['y']>=0)&(t['y']!=3);teacher_data={k:ro(v[keep]) for k,v in t.items()}
   pred={};requests={};features={};mix={};reference=dict(z,source=ro(np.concatenate([p['reference_source'] for p in ps])))
   old=K['decide'](reference,K['predict'](reference,'ledger_paired',self.parent.models['ledger_paired']),self.parent.gates.get('ledger_paired_profit'),'profit');requests['4K_profit_frozen']=ro(old)
   for mode in LM:
    features[mode]=ro(L['basis'](z,np.arange(len(z['i'])),mode,self.tc));pp,pr=L['pred'](reference,mode,self.tc,self.models[mode]);pred[mode]=ro(pp);mix[mode]=ro(pr)
    gated=L['decision'](z,pp,self.gates.get(mode));requests[mode+'_gated']=ro(gated);requests[mode+'_shadow']=ro(L['decision'](z,pp,0));r=z['r'];requests[mode+'_cooperative']=ro(np.where(gated==r,old,np.where(old==r,gated,np.minimum(gated,old))))
   self.lanes[key]=MappingProxyType(dict(teacher=teacher,data=MappingProxyType(z),fit_data=MappingProxyType(fit),teacher_data=MappingProxyType(teacher_data),paths=tuple(ps),features=MappingProxyType(features),predictions=MappingProxyType(pred),mixtures=MappingProxyType(mix),requests=MappingProxyType(requests),fit_callable=L['fit'],teacher_callable=L['train_teacher'],reference_only=True))
   self.stats.update(paths=len(ps),events=len(z['i']),nonempty=int(bool(len(z['i']))),known=int(z['joint'].sum()),hazard_known=int(((z['haz']>=0)&(z['haz']<3)).sum()),censored=int((z['haz']==3).sum()),teacher_rows=len(teacher_data['y']),policy_interfaces=10,reference_requests=sum(len(v) for v in requests.values()))
  return dict(self.stats,recipient_origins=len(self.lanes),lanes=len({k[0] for k in self.lanes}),fit_called=False,authority_changed=False)
 def fold(self,key,early,split,teacher_coefficients):
  x=self.lanes[key];z=x['fit_data'];t=z['times'];assert early<split;mask=(t>=early)&(t+32000<split)
  return dict(teacher=signature(L['train_teacher']).bind(x['teacher_data'],split),learners={m:signature(L['fit']).bind(z,ro(mask),m,teacher_coefficients) for m in LM},calibration_mask=ro(t>=split))
 def fit(self,*a,**k):raise PermissionError('4L fitting disabled')
class StructuralReceiver:
 def __init__(self,parent):
  self.parent=parent;self.q=parent.q;self.month=parent.month;self.cache={};self.lanes={};self.stats=Counter();self.models,self.gates=bank(MD,self.month)
  for ident,p in parent.cache.items():self.cache[ident]=self.block(p)
 def block(self,p):
  z=p['data'];q=self.q;f=int(z['f'][0]);s=int(z['s'][0]);end=endpoint(p['packet']);ready=p['ready'];r=int(z['r'][0]);bound=min(ready,end+1) if end>=f else f+1
  # Actual future after settlement is censored; full virtual paths can supply retrospective labels.
  lab_bound=bound if p['book']==0 else min(ready,len(q));a=M['scan'](q[:lab_bound],z['f'],z['s'],True)[0];idx=np.flatnonzero((a[:,0]>0)&(a[:,1]<=0)&((r<=0)|(a[:,0]<r))&(f+a[:,0]<bound));v=a[idx];off=v[:,0].astype('i4');g=((((idx*2+s)*2+v[:,5])*3+v[:,3])*3+v[:,4])*4+v[:,2];assert (g>=0).all() and (g<1008).all()
  _,joint,signed,known=labels(q[:bound],self.parent.gap[:bound],p['packet'],off,end);cash=np.asarray(p['packet']['grades']['reference']['cash']).reshape(3);damage=((cash[None,:]>0)&(signed+cash[None,:]<=0)&known).any(1);complete=v[:,7]!=NA
  data=dict(f=z['f'],s=z['s'],r=z['r'],t=z['times'],i=np.zeros(len(off),'i4'),g=g.astype('i4'),off=off,delta=np.where(joint,signed.min(1),0).astype('i4'),joint=joint,damage=damage,complete=complete,rec=complete&(v[:,7]>0),opp=complete&(v[:,8]>0),mark=v[:,1],max=v[:,7]);return dict(p,M={k:ro(a) for k,a in data.items()},structure=ro(v),severity=ro(np.where(joint,(-signed).min(1),0)))
 def consume(self):
  for key,kl in self.parent.lanes.items():
   teacher=kl['teacher'];ps=[self.cache[p['identity']] for p in kl['paths']];z=aggregate(ps,'M');fit=dict(z)
   if teacher[0]==2:fit['delta']=ro(np.concatenate([p['severity'] for p in ps]).astype('i4'))
   # Original group and aggregate inputs; estimates/fitting deferred.
   requests={}
   for mode in MM:
    if mode in self.models:requests[mode+'_shadow']=ro(M['request'](z,self.models[mode],0));requests[mode+'_gated']=ro(M['request'](z,self.models[mode],self.gates.get(mode)))
    else:requests[mode+'_shadow']=requests[mode+'_gated']=ro(z['r'])
   a=M['agg'](fit,np.ones(len(z['f']),bool));assert a.shape==(1008,8)
   self.lanes[key]=MappingProxyType(dict(teacher=teacher,data=MappingProxyType(z),fit_data=MappingProxyType(fit),paths=tuple(ps),atlas=ro(a),requests=MappingProxyType(requests),aggregate_callable=M['agg'],estimate_callable=M['estimates'],reference_only=True))
   self.stats.update(paths=len(ps),landmarks=len(z['i']),nonempty=int(bool(len(z['i']))),known=int(z['joint'].sum()),complete=int(z['complete'].sum()),recovery=int(z['rec'].sum()),opposite_only=int((z['complete']&~z['rec']&z['opp']).sum()),policy_interfaces=3,reference_requests=sum(len(v) for v in requests.values()))
  return dict(self.stats,recipient_origins=len(self.lanes),lanes=len({k[0] for k in self.lanes}),fit_called=False,authority_changed=False)
 def fold(self,key,early,split):
  z=self.lanes[key]['fit_data'];assert early<split;t=z['t'];mask=ro((t>=early)&(t+32000<split));return dict(aggregate=signature(M['agg']).bind(z,mask),estimators={m:M['estimates'] for m in MM},calibration_mask=ro(t>=split))
 def fit(self,*a,**k):raise PermissionError('4M fitting disabled')
