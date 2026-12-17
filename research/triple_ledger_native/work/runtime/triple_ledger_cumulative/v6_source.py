"""V6 original feature and frozen-head expressions, with original fit driver disabled."""
import ast
import numpy as np, joblib, json
from pathlib import Path
from r34_source import original_functions
class OriginalV6:
 def __init__(self,root,v4,v5):
  self.root=Path(root);self.h=joblib.load(self.root/'heads.joblib');self.au=joblib.load(Path(v5)/'authority.joblib');self.threshold=json.loads((Path(v4)/'competing_selection.json').read_text())['thresholds']['Competing_opportunity']['0.25']
  self.f=original_functions(self.root/'dual.py',{'transform','basis','fixed','ridge'});self.f['th']=self.threshold
  tree=ast.parse((self.root/'dual.py').read_text());f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='feats');a=next(n for n in f.body if isinstance(n,ast.Assign) and n.targets[0].id=='cols');b=next(n for n in f.body if isinstance(n,ast.Assign) and n.targets[0].id=='old');c=next(n for n in f.body if isinstance(n,ast.Assign) and n.targets[0].id=='x');self.feature_code=compile(ast.Module(body=[a,b,c],type_ignores=[]),str(self.root/'dual.py'),'exec')
  t=ast.parse((self.root/'stream_features.py').read_text());body=next(n for n in t.body if isinstance(n,ast.For)).body;self.stream_code=compile(ast.Module(body=[n for n in body if isinstance(n,ast.Assign) and n.targets[0].id=='xx'],type_ignores=[]),str(self.root/'stream_features.py'),'exec')
  assert self.h['scaler'].n_features_in_==389
 def calculate(self,raw,x,q,d):
  n=len(raw);i=np.arange(n);a=dict(ps=raw[:,:5],base=raw[:,5],opp=raw[:,6:8],diff=raw[:,8:21],context=raw[:,21:29],hour=raw[:,29].astype('i8'));ns=dict(np=np,a=a,i=i,r={'x':x},q=q,d=d,s=q);exec(self.feature_code,ns);features=np.nan_to_num(ns['x'],nan=0,posinf=0,neginf=0).astype('f4');exec(self.stream_code,ns);stream=np.clip(np.nan_to_num(ns['xx'],nan=0,posinf=0,neginf=0),-1,1).astype('f4');z=self.f['transform'](features,self.h['scaler']);models=self.h['models'];aa=[z@models[f'a{k}'] for k in range(2)];p=np.zeros((n,12),'f4');p[:,0]=a['base'];p[:,1:3]=a['opp'];p[:,3:5]=np.clip(np.column_stack([u[:,0] for u in aa]),.01,.99);p[:,5:7]=np.column_stack([u[:,1] for u in aa]);p[:,7:9]=np.clip(np.column_stack([z@models[f'v{k}'] for k in range(2)]),.01,.99);p[:,9]=self.au['fit']['Static_fusion'].predict_proba(np.clip(self.au['scaler'].transform(self.f['basis'](a)),-6,6))[:,1];p[:,10:12]=a['ps'][:,:2];vol=np.digitize(a['context'][:,0],self.au['volcuts']);tr=np.where(a['context'][:,1]<-self.au['trendcut'],0,np.where(a['context'][:,1]>self.au['trendcut'],2,1));g=np.zeros((n,5),'i4');g[:,1]=1+(a['hour']//4)*9+vol*3+tr;g[:,2]=55+self.h['clusters'].predict(np.clip(self.h['scaler'].transform(features)[:,:110],-5,5));g[:,3]=119+vol*16+(p[:,0]>.5)*8+(p[:,9]>.5)*4+(p[:,10]>.5)*2+(p[:,11]>.5);g[:,4]=167+(a['hour']//4)*16+(p[:,0]>.5)*8+(p[:,3]>p[:,4])*4+(p[:,5]>p[:,6])*2+(p[:,7]>p[:,8]);assert g.max()<263
  return np.ascontiguousarray(np.column_stack((features,stream,p,g)),dtype='f8')
