"""Frozen V3 R5C/D/E expressions, using the original source AST, never fitting."""
import ast,json
from pathlib import Path
import numpy as np
from r5_source import OriginalR5,MODES,DT
from r34_source import original_functions
class OriginalR5CDE(OriginalR5):
 def __init__(self,root):
  super().__init__(root);self.life=dict(np.load(self.root/'lifecycle_coeff.npz',allow_pickle=False));self.life_select=json.loads((self.root/'lifecycle_selection.json').read_text());self.gates=original_functions(self.root/'lifecycle.py',{'gates'})['gates'];self.gates.__globals__['pivot']=float(self.life['pivot']);self.names=tuple(self.life_select['thresholds']);assert len(self.names)==8
  # Execute exactly original frozen score construction from the grader, not the file's fitting/grade loops.
  load=next(n for n in ast.parse((self.root/'lifecycle_grade.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='load');body=[]
  for node in load.body:
   if isinstance(node,ast.For):body.append(node)
   elif isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Subscript):body.append(node)
  self.score_code=compile(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])),str(self.root/'lifecycle_grade.py'),'exec')
  # R5C and R5D expressions from evaluate.py monthly grading loop.
  tree=ast.parse((self.root/'evaluate.py').read_text());loop=next(n for n in tree.body if isinstance(n,ast.For) and any(isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='d1' for t in x.targets) for x in n.body));cd_nodes=[x for x in loop.body if isinstance(x,ast.For) and isinstance(x.target,ast.Tuple) and any(isinstance(t,ast.Name) and t.id=='label' for t in x.target.elts) or isinstance(x,ast.Assign) and (any(isinstance(t,ast.Name) and t.id in ('d1','v','d2') for t in x.targets) or any(isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=='scores' and isinstance(t.slice,ast.Constant) and t.slice.value=='R5D_parent_blend' for t in x.targets))];calibration_loop=cd_nodes[0];assert isinstance(calibration_loop,ast.For);calibration_loop.iter.elts=calibration_loop.iter.elts[1:];self.cd_code=compile(ast.fix_missing_locations(ast.Module(body=cd_nodes,type_ignores=[])),str(self.root/'evaluate.py'),'exec')
 def calculate_extra(self,x,q,f,parent,base=None):
  if base is None:base=self.calculate(x,q,f,True)
  r=np.empty(len(x),DT);r['x']=x[:,:228];r['f']=f
  # Original R5C asymmetric calibration and R5D frozen parent blend.
  sel=self.selection;z={};modes=base[:,368:380].reshape(-1,2,6)
  def score(z,ext,b,s):
   if not ext:
    raise AssertionError('R5A separately connected')
   return np.column_stack((modes[:,0,MODES.index(b)],modes[:,1,MODES.index(s)]))
  scope=dict(np=np,r=r,p=parent,z=z,chosen=sel['chosen'],scale=sel['scale'],best=(None,sel['blend_weight']),getscore=score,scores={});exec(self.cd_code,scope);c=scope['scores']['R5C_asymmetric'];d=scope['scores']['R5D_parent_blend']
  # Original lifecycle local moments and smooth mixture. Use the same basis as R5B.
  gates=[];local=[];v={}
  for s in range(2):
   X=base[:,s*180:(s+1)*180];G=self.gates(r,s);gates.append(G)
   for typ in ('reference','native'):
    parts=[X@self.life[f'{typ}_{s}_{k}'] for k in range(4)];local.extend(parts);v[f'{typ}_{s}']=sum(G[:,k,None]*parts[k] for k in range(4))
  p=(parent-2)/4;out={'parent':p};exec(self.score_code,dict(np=np,p=p,out=out,v=v));assert tuple(out)==self.names
  scores=np.column_stack([out[k] for k in self.names]);sides=np.column_stack([out[k][:,1]>out[k][:,0] for k in self.names]);diag=np.column_stack([out[k].max(1)>=self.life_select['thresholds'][k] for k in self.names]);return np.ascontiguousarray(np.column_stack((c,c[:,1]>c[:,0],d,d[:,1]>d[:,0],*gates,*local,*v.values(),scores,sides,diag)),dtype='f4')
