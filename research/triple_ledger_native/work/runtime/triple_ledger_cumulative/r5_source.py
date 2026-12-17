"""Invoke immutable V3 source functions; never execute original top-level fitting."""
import json
from pathlib import Path
import numpy as np
from r34_source import original_functions
MODES=('ledger','imitation','hybrid','native','economic','transfer')
HEADS=('ledger','imitation','native','economic')
DT=np.dtype([('x','<f4',(228,)),('f','<i4')])
class OriginalR5:
 def __init__(self,root):
  self.root=Path(root);self.basis=original_functions(self.root/'formula.py',{'basis'})['basis'];self.head=original_functions(self.root/'evaluate.py',{'head'})['head'];self.selection=json.loads((self.root/'selection.json').read_text());self.coeff={ext:dict(np.load(self.root/f'coeff_{ext}.npz',allow_pickle=False)) for ext in (False,True)}
 def calculate(self,x,q,f,extended=False):
  r=np.empty(len(x),DT);r['x']=x[:,:228];r['f']=f;c=self.coeff[extended];z={};terms=[];heads=[];modes=[]
  for s in range(2):
   X,names=self.basis(r,q,s,extended);assert np.array_equal(c['names'],names);terms.append(X)
   for typ in HEADS:
    v=X@c[f'{typ}_{s}'];z[f'{extended}_{typ}_{s}']=v;heads.append(v)
   modes.append(np.column_stack([self.head(z,extended,s,m) for m in MODES]))
  if extended:return np.ascontiguousarray(np.column_stack((*terms,*heads,*modes,*[modes[1][:,i]>modes[0][:,i] for i in (0,1,3)])),dtype='f4')
  chosen=self.selection['chosen']['False'];sc0=modes[0][:,MODES.index(chosen['buy'])];sc1=modes[1][:,MODES.index(chosen['sell'])]
  return np.ascontiguousarray(np.column_stack((*terms,*heads,*modes,modes[1][:,0]>modes[0][:,0],sc1>sc0)),dtype='f4')
