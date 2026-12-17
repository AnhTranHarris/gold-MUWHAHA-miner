"""Bounded causal teacher transport and original later LN reference scanners.
No fitting, no promotion. Unknown universe negatives and roles stay masked.
"""
from ln26_29_connection import W,R,D,func,predict,run,js
from ln17_25_connection import LN1725Receiver
from pathlib import Path
import numpy as np,pandas as pd,tempfile,subprocess

class TeacherReceiver:
 def __init__(self,front,streams,lanes):
  self.front=front;self.streams=streams;self.lanes=lanes;self.books={};self.destinations={}
 def connect(self):
  src=LN1725Receiver(self.front);counts={};unique={}
  for b in range(3):
   refs=src.references(b);self.books[b]={};unique[b]=len(refs)
   for n,stream in self.streams.items():
    t,f,x=stream[:3]
    lo=np.searchsorted(refs[:,2],f-1000,'left');hi=np.searchsorted(refs[:,2],f+1000,'right');j=np.minimum(lo,max(0,len(refs)-1));valid=(hi-lo==1)
    if len(refs):
     r=refs[j];valid&=(t<r[:,3])&(f<=r[:,3]);ready=r[:,5];side=r[:,4];cash=r[:,6]
    else:ready=np.zeros(len(t),'i8');side=np.zeros(len(t),'i8');cash=np.zeros(len(t),'i8');valid[:]=False
    if len(stream)==4:valid&=side==stream[3]
    self.books[b][n]=dict(x=x,decision_ms=t,fill_ms=f,known=valid,ready_ms=np.where(valid,ready,-1),direction=np.where(valid,side,0),signed_cash=np.where(valid,cash,0),objective_cash=np.where(valid,cash*(-1 if b==2 else 1),0),role_known=np.zeros(len(t),bool),novelty_known=np.zeros(len(t),bool),negative_known=np.zeros(len(t),bool))
  for key,lane in self.lanes.items():
   b,s=lane['source'];self.destinations[key]=(b,s)
   for n in self.streams:
    p=self.books[b][n];v=p['known']&(p['direction']==(1 if s==0 else -1));counts[n]=counts.get(n,0)+int(v.sum())
  return dict(unique_book_teachers=unique,known_side_matched_deliveries=counts,teacher_interfaces=len(self.destinations)*len(self.streams),role_labels_known=0,novelty_labels_known=0,off_window_negatives_known=0,fit_called=False)
 def read(self,key,name,cutoff_ms):
  b,s=self.destinations[key];r=self.books[b][name];valid=r['known']&(r['direction']==(1 if s==0 else -1))&(r['ready_ms']<cutoff_ms);x=r['x'];return dict(features=(x[:,s] if x.ndim==3 else x)[valid],**{k:v[valid] for k,v in r.items() if k!='x'},fit_allowed=False)

DAY=86400000

def build():
 for stage,source in [('LN30','fast'),('LN30','fast_struct'),('LN30','trajectory'),('LN31','quote_geometry'),('LN31','episode'),('LN32','corrective'),('LN33','replay')]:
  subprocess.run(['g++','-O2','-std=c++17',str(R/stage/(source+'.cpp')),'-o',str(W/('ln_later_'+source))],check=True)

 subprocess.run(['g++','-O2','-std=c++17',str(W/'ln33_adverse_shadow.cpp'),'-o',str(W/'ln_later_adverse')],check=True)

def scan(root,name,ids,width):
 ids.astype('u4').tofile(root/'ids.bin');x=run('ln_later_'+name,[root/'q.bin',root/'ids.bin'],np.dtype('f4')).reshape(-1,width);assert len(x)==len(ids);return x

def paired(stage,name,x):return np.column_stack([predict(D(stage)/(name+str(s)+'.txt'),x) for s in range(2)])

class LaterReceiver:
 def __init__(self,parent,ln31=None,ln30=None):self.parent=parent;self.q=parent.q;self.streams={};self.lanes={};self.receipt={};self.ln31=ln31;self.ln30=ln30
 def connect(self):
  q=self.q;tq=q['t'];a,p=self.parent.parent_expert;t=a['t'];f=a['f'];j=np.searchsorted(tq,t,'right')-1
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);q.tofile(root/'q.bin')
   # Original independent half/one second candidate clock and exact scanners.
   ids=np.r_[0,np.flatnonzero(tq[1:]//500!=tq[:-1]//500)+1];tt=tq[ids];k=np.searchsorted(tq,tt,'right');ok=k<len(q);ids=ids[ok];tt=tt[ok];ff=tq[k[ok]]
   x=scan(root,'fast',ids,155);extra=func('LN30','role.py','extra',dict(DAY=DAY));xr=extra(x,tt);xs=scan(root,'fast_struct',ids,256);xx=func('LN30','structural.py','feat',dict(extra=extra,F=155))(xs,tt);tr=scan(root,'trajectory',ids,144);side_x=func('LN30','trajectory_rank.py','side_x');d=D('LN30');u=predict(d/'unique.lgb',x)[:,1:3];m=predict(d/'mass.lgb',x);di=predict(d/'direction.lgb',x);rp=predict(d/'role.lgb',xr);sp=predict(d/'structural.lgb',xx);ec=np.column_stack([predict(d/('economic_'+s+'.lgb'),x) for s in ('buy','sell')]);tp=np.stack([np.column_stack([predict(d/(n+'.lgb'),side_x(tr,s)) for n in ('trajectory_global','trajectory_rank')]) for s in (1,-1)],1)
   self.streams['LN30_fast']=(tt,ff,x,np.column_stack([u,m*di,m*(1-di),ec]));self.streams['LN30_role']=(tt,ff,xr,rp);self.streams['LN30_structural']=(tt,ff,xx,sp);self.streams['LN30_trajectory']=(tt,ff,np.stack([side_x(tr,s) for s in (1,-1)],1),tp)
   if self.ln30 is not None:
    assert not set(self.streams)&set(self.ln30.streams);self.streams.update(self.ln30.streams)
   print('LN30',len(tt),flush=True)
   if self.ln31 is not None:
    self.streams.update({k:v for k,v in self.ln31.streams.items() if k in ('LN31_short','LN31_full','LN31_no_grid','LN31_episode','LN31_joint','LN31_uncertain')});uv=self.ln31.forecasts['uncertain'];base=self.ln31.x['control']
   else:
    geom=scan(root,'quote_geometry',j,170);epi=scan(root,'episode',j,156);ng=np.r_[0:7,11:162];cols={'short':np.r_[0:7,11:92,112:132],'full':np.arange(170),'no_grid':ng}
    for n,c in cols.items():self.streams['LN31_'+n]=(t,f,geom[:,c],paired('LN31',n,geom[:,c]))
    ex=np.column_stack([geom[:,ng],epi]);self.streams['LN31_episode']=(t,f,epi,paired('LN31','episode',epi));self.streams['LN31_joint']=(t,f,ex,paired('LN31','joint',ex));base=func('LN32','fit.py','basefeat',dict(DAY=DAY))(t,p);win=func('LN31','uncertain_state.py','window',jit=True);uf=func('LN31','uncertain_state.py','features',dict(window=win));ux=np.column_stack([base,uf(t,p,q['b'][j],q['a'][j])]);uv=paired('LN31','uncertain',ux);self.streams['LN31_uncertain']=(t,f,ux,uv)
   # Single complete LN32 source receiver, preserving all four original cycles.
   from ln32_complete_connection import LN32Receiver
   self.ln32=LN32Receiver(self.parent,journal=self.ln31.journal if self.ln31 is not None else None)
   self.receipt['LN32']=self.ln32.connect();self.streams.update(self.ln32.streams)
   self.ln32_learning=None
   if self.ln32.journal is not None and self.parent.front.month in range(5,10):
    from ln32_complete_connection import prepare_learning
    self.ln32_learning={b:prepare_learning([self.ln32],b,int(q['t'][-1])+1) for b in range(3)}
    self.receipt['LN32']['native_stage_one_bindings']=sum(v['arguments'] is not None for x in self.ln32_learning.values() for k in ('adjudicators','selectors') for v in x[k].values())
    self.receipt['LN32']['posterior_selectors_deferred_until_authorized_fit']=sum(len(x['posterior_dependencies']) for x in self.ln32_learning.values())
   print('LN32',len(t),flush=True)
   # Single LN33 receiver with original frozen reference and separate adverse learner.
   from ln33_complete_connection import LN33Receiver
   self.ln33=LN33Receiver(self.parent,base,uv,journal=self.ln31.journal if self.ln31 is not None else None)
   r33=self.ln33.connect();self.receipt['LN33']=r33;self.streams.update(self.ln33.streams);self.adverse_stream=self.ln33.adverse_stream
   self.receipt.update({k:r33[k] for k in ('direct_anchors','ln33_closed','ln33_valid','adverse_valid','adverse_coordinates','adverse_path_records','adverse_deliveries')})
   self.ln33_learning=None
   if self.ln33.journal is not None and self.parent.front.month in range(5,10):
    from ln33_complete_connection import prepare_learning
    self.ln33_learning={b:prepare_learning([self.ln33],b,int(q['t'][-1])+1) for b in range(3)}
    r33['native_selector_bindings']=sum(v['arguments'] is not None for x in self.ln33_learning.values() for v in x['selectors'].values())
  stats={n:0 for n in self.streams}
  for key,lane in self.parent.lanes.items():
   book,side=lane['source'];paths=[]
   for path in lane['paths']:
    cutoff=path['snapshots']['LN27']['candidate_fill_ms'];snaps={}
    for n,(tt,ff,x,p) in self.streams.items():
     k=np.searchsorted(tt,cutoff,'left')-1
     if k<0 or ff[k]>cutoff:continue
     snaps[n]=dict(decision_ms=int(tt[k]),features=x[k,side] if x.ndim==3 else x[k],reference_forecast=p[k,side] if p.ndim==3 else p[k]);stats[n]+=1
    if book==2:
     at,af,ax=self.adverse_stream;k=np.searchsorted(at,cutoff,'left')-1
     if k>=0 and af[k]<=cutoff:snaps['LN33_adverse']=dict(decision_ms=int(at[k]),features=ax[k],reference_forecast=None);self.receipt['adverse_deliveries']+=1
    paths.append(dict(identity=path['identity'],ready_ms=path['ready_ms'],signed_cash=path['signed_cash'],objective_cash=path['objective_cash'],snapshots=snaps,reference_only=True))
   self.lanes[key]=dict(source=lane['source'],paths=paths)
  teach=TeacherReceiver(self.parent.front,{n:(t,f,x) for n,(t,f,x,p) in self.streams.items()},self.lanes);self.teachers=teach;self.adverse_teachers=TeacherReceiver(self.parent.front,{'LN33_adverse':self.adverse_stream},{k:v for k,v in self.lanes.items() if v['source'][0]==2});self.receipt['adverse_teacher']=self.adverse_teachers.connect();self.receipt.update(deliveries=stats,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),teacher=teach.connect(),fit_called=False,authority_changed=False,reference_only=True);return self.receipt
if __name__=='__main__':build()
