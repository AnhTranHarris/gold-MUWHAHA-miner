"""Decision-time research shadow using only received quote prefix, frozen prior
specialists and the actual full native offer frame. No hindsight teacher import.
Every original callback output and decision remains unchanged.
"""
import numpy as np,joblib
from pathlib import Path
from shard import Shards,KEYS
from features import projection,shape,action_features
from hold_port import HoldPort
from train import action_pair,entry_scores,edecide,hold_scores,choose,regime
D=Path(__file__).resolve().parent
class LiveCapture(Shards):
 def __init__(self,path,m,n):
  super().__init__(path,dict(month=m,quotes=n,scope='causal native entry/hold shadow',no_authority=True),limit=4096)
  self.model=joblib.load(D/f'entry_model_m{m:02}.joblib')
  self.projections={};self.records=[];self.entry_predictions=[]
 def capture(self,joint,k,d,t,state,original,dual,row,result):
  super().capture(joint,k,d,t,state,original,dual,row,result)
  assert self.buf and self.buf[-1][0][0]==k # bounded run <4096 offers
  z={key:np.asarray(v)[None] for key,v in zip(KEYS,self.buf[-1])};ctx=projection(z)[0]
  self.projections[k]=(d,result,ctx)
  if result in (0,1):
   b=np.array([result]);s,v=entry_scores(self.model,ctx[None],b);sel=edecide(s,v,b)[0]
   self.entry_predictions.append(np.r_[k,d,result,sel,s.ravel(),v.ravel()])
class LiveShadowPort(HoldPort):
 def __init__(self,lib,h,q,m,*,capture):
  super().__init__(lib,h,q,m)
  self.capture=capture;self.shadow_model=joblib.load(D/f'hold_model_m{m:02}.joblib');self.advice=[];self.predictions=[];self.shadow_error=None
  assert max(self.shadow_model['training_months'])<m
 def callback(self,family,trade,f,s,j,act,pred,trend,fixed,sc9,pr9,ma9):
  n=super().callback(family,trade,f,s,j,act,pred,trend,fixed,sc9,pr9,ma9)
  if n<0:return n
  try:
   d,b,ctx=self.capture.projections[trade//2];assert d==f-1 and d<j and b==s,(trade,d,b,f,s)
   if family==7:
    if not n:return n
    a=np.ctypeslib.as_array(act,shape=(71,))[:n].copy();p=np.ctypeslib.as_array(pred,shape=(213,))[:n*3].reshape(-1,3).copy();fixed0=int(fixed[0]);scr=np.column_stack([p,np.full(n,trend[0]/4)])
   else:
    mask=np.ctypeslib.as_array(ma9,shape=(13,));a=np.flatnonzero(mask);a=a[a>0]
    if not len(a):return n
    score=np.ctypeslib.as_array(sc9,shape=(13,))[a];val=np.ctypeslib.as_array(pr9,shape=(13,))[a]
    fixed0=int(a[np.argmax(score)]) if score.max()>=.15 else 0;scr=np.column_stack([score,score,val,np.zeros(len(a))])
   a=np.r_[0,a];scr=np.vstack([np.zeros((1,4)),scr]);u=np.flatnonzero(a==fixed0);assert len(u)==1
   # HFT7 fallback shares trend coordinate in original training.
   if family==7:scr[0,3]=trend[0]/4
   X=np.column_stack([np.tile(np.r_[ctx,s,float(b==s)],(len(a),1)),np.tile(np.arcsinh(shape(self.q[:j+1],[[f,s,j]])[0]),(len(a),1)),scr,np.asarray([action_features(family,int(v)) for v in a])]).astype('f4')
   base=np.array([int(u[0])]);z=action_pair(X,np.repeat(X[base],len(a),axis=0));p=hold_scores(self.shadow_model['model'],{'X':z})
   rg=regime(X[base],np.array([[f,s,j,family,fixed0]]));pick=[int(a[choose(np.array([0]),np.array([len(a)]),base,p,i,rg,self.shadow_model['support'])[0]]) for i in range(3)]
   self.advice.append((family,trade,f,s,j,fixed0,*pick))
   self.predictions.extend(np.column_stack([np.tile([family,trade,f,s,j,fixed0],(len(a),1)),a,p]))
  except Exception as e:
   import traceback
   self.shadow_error=traceback.format_exc();print(self.shadow_error,flush=True) # diagnostics must never alter original callback result
  return n
 def receipt(self):
  assert self.shadow_error is None,self.shadow_error
  r=super().receipt();r['new_shadow_advice_rows']=len(self.advice);r['new_shadow_alternatives']=len(self.predictions);r['teacher_library_in_decision_process']=False
  return r
