"""Original V4 inputs and frozen entry scorer. No training or live trade authority."""
import ast,json
from pathlib import Path
import numpy as np,joblib
from r34_source import original_functions
from r5_source import HEADS
class ArchiveArrays(dict):
 @property
 def files(self):return tuple(self)
class FrozenProbability:
 def __init__(self,p):self.p=p
 def predict_proba(self,x):return np.column_stack((1-self.p,self.p))
class OriginalV4:
 def __init__(self,root):
  self.root=Path(root);e=self.root/'entry_whatif.py';c=self.root/'competing.py';func=next(n for n in ast.parse(e.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='get');start=next(i for i,n in enumerate(func.body) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='a');end=next(i for i,n in enumerate(func.body) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Tuple) and [v.id for v in n.targets[0].elts]==['y','v']);nodes=func.body[start:end]
  # Memory is supplied directly from the already connected original R4 evaluator.
  nodes=[n for n in nodes if not (isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='mm')];self.feature_code=compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(e),'exec');self.pair=original_functions(e,{'pair'})['pair'];self.paths=original_functions(e,{'paths'})['paths'];self.schedule=original_functions(c,{'schedule'})['schedule'];self.simple_schedule=original_functions(e,{'schedule'})['schedule'];self.fusion=joblib.load(self.root/'fusion_models.joblib');self.competing=joblib.load(self.root/'competing_heads.joblib');self.cal=json.loads((self.root/'calibration.json').read_text());self.comp_cal=json.loads((self.root/'competing_selection.json').read_text());self.names=tuple(self.cal['thresholds']);self.comp_names=tuple(self.comp_cal['thresholds']);self.keys=('p15','p30','late','late50','late100','end15','end30');self.models=[self.fusion[s,k] for s in range(2) for k in self.keys]+[self.competing[k] for k in ('15','30','late')];assert len(self.names)==21 and len(self.comp_names)==5
  # Exact original export_router.py coefficient folding. Independent sklearn pipeline comparison at validation.
  coeff=[];bias=[]
  for model in self.models:
   sc,lr=model.steps[0][1],model.steps[1][1];w=lr.coef_[0]/sc.scale_;b=lr.intercept_[0]-np.dot(w,sc.mean_);coeff.append(w);bias.append(b)
  self.weights=np.asarray(coeff);self.bias=np.asarray(bias);assert self.weights.shape==(17,131)
  self.candidates=original_functions(e,{'candidates'})['candidates'];self.candidates.__globals__['names']=list(self.names[:18]);self.comp_score=original_functions(c,{'scores'})['scores'];self.comp_score.__globals__.update(heads=self.fusion,m15=self.competing['15'],m30=self.competing['30'],mlate=self.competing['late'])
 def features(self,x,r1,r3,r4,r5a,r5b,r5cde):
  p={'r1':r1.reshape(-1,2,2),'r2':x[:,228:232].reshape(-1,2,2),'r3':r3[:,:4].reshape(-1,2,2)};z=ArchiveArrays();l=ArchiveArrays();r={'x':x[:,:228]}
  for ext,base,off in ((False,r5a,202),(True,r5b,360)):
   for s in range(2):
    for j,k in enumerate(HEADS):z[f'{ext}_{k}_{s}']=base[:,off+s*4+j]
  # R5E block: C/D 6, context 8, 80 local, then 20 mixed moments in side/population order.
  for s in range(2):
   for j,k in enumerate(('reference','native')):l[f'{k}_{s}']=r5cde[:,94+10*s+5*j:99+10*s+5*j]
  ns=dict(np=np,p=p,z=z,l=l,r=r,mm=r4[:,:6].reshape(-1,2,3),pair=self.pair);exec(self.feature_code,ns);assert ns['x'].shape==(len(x),131) and tuple(ns['sc'])==self.names[:18];return ns['x'],ns['sc']
 def calculate(self,x,r1,r3,r4,r5a,r5b,r5cde,ordinals,use_pipeline=False):
  X,sc=self.features(x,r1,r3,r4,r5a,r5b,r5cde);prob=np.column_stack([m.predict_proba(X)[:,1] for m in self.models]) if use_pipeline else 1/(1+np.exp(-np.clip(X@self.weights.T+self.bias,-60.,60.)));self.comp_score.__globals__.update(heads={(s,k):FrozenProbability(prob[:,7*s+j]) for s in range(2) for j,k in enumerate(self.keys)},m15=FrozenProbability(prob[:,14]),m30=FrozenProbability(prob[:,15]),mlate=FrozenProbability(prob[:,16]));p={k:prob[:,[j,j+7]] for j,k in enumerate(self.keys)};scores=self.candidates(sc,p);comp=self.comp_score(sc,X,np.asarray(ordinals,dtype='i8'));assert tuple(scores)==self.names and tuple(comp)==self.comp_names
  side=np.column_stack([np.argmax(scores[k],axis=1) for k in self.names]);pair=np.column_stack([scores[k] for k in self.names]);cp=np.column_stack([np.column_stack(comp[k]) for k in self.comp_names]);diag=np.column_stack([scores[k].max(1)>=t for k in self.names for t in self.cal['thresholds'][k].values()]+[comp[k][1]>=t for k in self.comp_names for t in self.comp_cal['thresholds'][k].values()]);direction=.2*prob[:,14]+.3*prob[:,15]+.5*prob[:,16];chosen,opp=comp['Competing_opportunity'];route=np.column_stack((chosen,opp,direction,opp>=self.comp_cal['thresholds']['Competing_opportunity']['0.25']));out=np.column_stack((X,prob,pair,side,cp,diag,route));assert out.shape==(len(x),329) and np.isfinite(out).all();return np.ascontiguousarray(out,dtype='f4')
