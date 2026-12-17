"""Original V5 sequence, contextual and adaptive authority. Never call fitting driver."""
import ast,json
from pathlib import Path
import numpy as np,joblib
from r34_source import original_functions
from v4_source import OriginalV4
class OriginalV5:
 def __init__(self,root,v4root):
  self.root=Path(root);s=self.root/'research.py';tree=ast.parse(s.read_text());self.cols_code=compile(ast.fix_missing_locations(ast.Module(body=[n for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='cols'],type_ignores=[])),str(s),'exec');env={'np':np};exec(self.cols_code,env);self.cols=env['cols'];assert len(self.cols)==132
  f=original_functions(s,{'feats','basis','features','online','score','schedule'});self.feats=f['feats'];self.basis=f['basis'];self.online=f['online'];self.score=f['score'];self.schedule=f['schedule'];self.au=joblib.load(self.root/'authority.joblib');f.update(cols=self.cols,**self.au);self.models=joblib.load(self.root/'sequence_heads.joblib');self.modelnames=tuple(self.models);assert self.modelnames==('native30','reference30','native_late','buy50','sell50');self.selection=json.loads((self.root/'selection.json').read_text());self.names=tuple(self.selection['thresholds']);assert len(self.names)==12
  self.v4names=tuple(json.loads((Path(v4root)/'calibration.json').read_text())['thresholds']);names_node=next(n for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='names');self.oldnames=tuple(ast.literal_eval(names_node.value));assert len(self.oldnames)==13
  # Original precompute expressions for context and 13 score differences. Use already received frozen V4 head outputs.
  node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='precompute');# source contains compound assignments expanded by AST
  chosen={'pbase','opp','diff','d','vol','trend','hour','context'};nodes=[n for n in node.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in chosen and n.targets[0].id!='pbase'];self.raw_code=compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(s),'exec')
 def raw(self,x,seq,v4,dt):
  r={'x':x[:,:228],'decision_t':np.asarray(dt,dtype='i8')};i=np.arange(len(x));X=self.feats(r,seq,i);ps=np.column_stack([self.models[k].booster_.predict(X,num_threads=1) for k in self.modelnames]);prob=v4[:,131:148];keys=('p15','p30','late','late50','late100','end15','end30');p={k:prob[:,[j,j+7]] for j,k in enumerate(keys)};z={k:v4[:,148+2*j:150+2*j] for j,k in enumerate(self.v4names)};ns=dict(np=np,p=p,z=z,i=i,r=r,names=self.oldnames);exec(self.raw_code,ns);base=.2*prob[:,14]+.3*prob[:,15]+.5*prob[:,16];raw=np.column_stack((ps,base,ns['opp'],ns['diff'],ns['context'],ns['hour']));assert raw.shape==(len(x),30);return X,raw
 def unpack(self,raw,meta,y,v):
  return dict(ps=raw[:,:5],base=raw[:,5],opp=raw[:,6:8],diff=raw[:,8:21],context=raw[:,21:29],hour=raw[:,29].astype('i8'),t=meta[:,1].astype('i8'),dt=meta[:,0].astype('i8'),f=meta[:,2].astype('i4'),y=y,v=v)
 def authority(self,X,raw,meta,y,v):
  a=self.unpack(raw,meta,y,v);ss,group,pr,prob=self.score(a);assert tuple(ss)==self.names;basis=self.basis(a);assert basis.shape[1]==19;dirs=np.column_stack([ss[k][0] for k in self.names]);op=np.column_stack([ss[k][1] for k in self.names]);threshold=np.column_stack([ss[k][1]>=t for k in self.names for t in self.selection['thresholds'][k].values()]);out=np.column_stack((X,raw,basis,pr,group,*prob.values(),dirs,op,threshold));assert out.shape==(len(X),492) and np.isfinite(out).all();return np.ascontiguousarray(out,dtype='f8')
