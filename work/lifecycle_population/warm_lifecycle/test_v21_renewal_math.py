"""Every frozen renewal state, all nine monthly banks, using original score AST."""
from pathlib import Path
import ast,json
import numpy as np
root=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative/original_v21'
p=root/'renewal_research.py';n=next(x for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='scores')
ns={'np':np};exec(compile(ast.Module(body=[n],type_ignores=[]),str(p),'exec'),ns)
score=ns['scores'];checked=0
for m in range(1,10):
 if m==1:tab=np.zeros((2,972,14),'f4')
 else:
  with np.load(root/f'renewal_table{m}.npz') as z:tab=z['table']
 d=np.stack([tab[0],tab[1],tab.mean(0)],axis=1)
 a=score(d.reshape(-1,14)).reshape(972,3,2)
 for st in range(972):
  ref=np.stack([tab[0,st],tab[1,st],tab[:,st].mean(0)])
  assert d[st].tobytes()==ref.tobytes() and a[st].tobytes()==score(ref).tobytes(),(m,st)
  checked+=1
print(json.dumps(dict(months=9,original_states=checked,exact=True)))
