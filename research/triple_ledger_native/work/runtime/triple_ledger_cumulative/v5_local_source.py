"""Source-native frozen local economic authority, excluding original fitting driver."""
import ast,json
from pathlib import Path
import numpy as np,joblib
from r34_source import original_functions
class OriginalLocal:
 def __init__(self,root,v4root):
  s=Path(root)/'local_authority.py';self.au=joblib.load(Path(root)/'authority.joblib');z=joblib.load(Path(root)/'local_authority.joblib');self.sc=z['scaler'];self.groups=z['clusters'];self.w=z['global_coef'];self.local=z['local_coef'];self.th=json.loads((Path(v4root)/'competing_selection.json').read_text())['thresholds']['Competing_opportunity'];f=original_functions(s,{'basis','targets','online','schedule'});self.basis=f['basis'];self.targets=f['targets'];self.online=f['online'];self.schedule=f['schedule'];self.selected=json.loads((Path(root)/'local_selection.json').read_text());self.seqcols=np.array([k*35+j for k in range(6) for j in [0,3,5,8,9,11,12,13,16,22,23,24,25]]);n=next(n for n in ast.parse(s.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='score');self.code=compile(ast.fix_missing_locations(ast.Module(body=n.body[:-1],type_ignores=[])),str(s),'exec');self.result=compile(ast.fix_missing_locations(ast.Expression(n.body[-1].value)),str(s),'eval');assert self.w.shape==(106,4) and self.local.shape==(32,106,4)
 def calculate(self,raw,seq,meta,y,v):
  a=dict(ps=raw[:,:5],base=raw[:,5],opp=raw[:,6:8],diff=raw[:,8:21],context=raw[:,21:29],t=meta[:,1],dt=meta[:,0],y=y,v=v);X=np.column_stack((np.ones(len(raw)),np.clip(self.sc.transform(np.column_stack((self.basis(a),a['context'],seq[:,self.seqcols]))),-5,5)));ns=dict(np=np,a=a,m=0,feat=lambda a,m:X,kmeans=self.groups,w=self.w,local=self.local,N=32,online=self.online,targets=self.targets,basis=self.basis,au=self.au);exec(self.code,ns);ss,opp,p,g,p2=eval(self.result,ns);out=np.column_stack((X,g,ns['globalp'],p,p2,*ss.values(),opp,*[opp>=t for t in self.th.values()]));assert out.shape==(len(raw),129) and np.isfinite(out).all();return np.ascontiguousarray(out,'f8')
 def prefix_cached(self,raw,seq,meta,y,v,cache):
  # Cache immutable row inference only; original chronological residual function is unchanged.
  rows=[]
  for i in range(len(raw)):
   k=(int(meta[i,0]),raw[i].tobytes(),seq[i].tobytes());r=cache.get(k)
   if r is None:
    r=self.calculate(raw[i:i+1],seq[i:i+1],meta[i:i+1],y[i:i+1],np.zeros((1,2),bool))[0];cache[k]=r
   rows.append(r)
  a=np.stack(rows);g=a[:,106].astype('i8');p=np.ascontiguousarray(a[:,111:115]);valid=v[:,1]&(meta[:,1]-meta[:,0]<=2000);p2=self.online(p,meta[:,1].copy(),meta[:,0].copy(),valid,self.targets(y),g);a[-1,115:119]=p2[-1];d2=.65*(p2[-1,2]-p2[-1,0])+.35*(p2[-1,3]-p2[-1,1]);r=raw[-1:];b=self.basis(dict(ps=r[:,:5],base=r[:,5],opp=r[:,6:8],diff=r[:,8:21],context=r[:,21:29]));prob=self.au['fit']['Static_fusion'].predict_proba(np.clip(self.au['scaler'].transform(b),-6,6))[0,1];a[-1,122]=d2>0;a[-1,123]=(d2+.35*(prob-.5))>0;return a[-1]
