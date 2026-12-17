"""Original delayed-entry basis, twelve fitted heads and source score expressions."""
import ast,json
from pathlib import Path
import numpy as np,joblib
from r34_source import original_functions
class OriginalTransition:
 def __init__(self,root):
  self.root=Path(root);s=self.root/'transition_research.py';f=original_functions(s,{'basis','schedule'});self.basis=f['basis'];self.schedule=f['schedule'];self.models=joblib.load(self.root/'transition_heads.joblib');self.selection=json.loads((self.root/'transition_selection.json').read_text());self.clocks=('1s','3s','quote_event');self.names=('Parent_direction','Transition_direction','Economic_direction','Transition_joint');self.dtype=np.dtype([('decision','<i8'),('fill','<i8'),('ordinal','<i4'),('ready','<i4'),('strict15','<i4'),('strict30','<i4'),('x','<f4',(105,)),('y','<i4',(2,5))],align=True);assert self.dtype.itemsize==496
  n=next(n for n in ast.parse(s.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='score');self.code=compile(ast.fix_missing_locations(ast.Module(body=n.body[:-1],type_ignores=[])),str(s),'exec');self.result=compile(ast.fix_missing_locations(ast.Expression(n.body[-1].value)),str(s),'eval')
 def calculate(self,raw,dt,trig,feature,kind):
  clock=self.clocks[kind];a=dict(ps=raw[:,:5],base=raw[:,5],opp=raw[:,6:8],diff=raw[:,8:21],context=raw[:,21:29],dt=np.asarray(dt,'i8'));r=np.zeros(len(raw),self.dtype);r['decision']=trig;r['x']=feature;ns=dict(np=np,a=a,r=r,clock=clock,models=self.models,basis=self.basis);exec(self.code,ns);result=eval(self.result,ns);assert tuple(result)==self.names;X=ns['x'];pp=ns['pp'];pairs=np.column_stack([np.column_stack(result[k]) for k in self.names]);threshold=np.column_stack([result[k][1]>=t for k in self.names for t in self.selection['thresholds'][clock+':'+k].values()]);out=np.column_stack((X,pp,pairs,threshold));assert out.shape==(len(raw),163) and np.isfinite(out).all();return np.ascontiguousarray(out,'f8')
