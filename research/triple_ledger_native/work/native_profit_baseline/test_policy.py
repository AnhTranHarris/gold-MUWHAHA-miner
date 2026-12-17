import sys,numpy as np
from pathlib import Path
from types import SimpleNamespace
D=Path(__file__).resolve().parent;sys.path[:0]=[str(D.parent/'runtime/triple_ledger_cumulative'),str(D)]
from inherited_dual_entry.route_handoff import FRAME
from policy import ProfitBaseline
r=np.zeros(1,FRAME);r['valid']=1;r['value'][0,0,:,31:38]=[[.70]*7,[.66]*7];r['value'][0,1,:,2]=[.4,.6]
b=SimpleNamespace(frames=r,loss_valid=np.ones(1,'u1'),states=np.array([6],'i1'))
p=ProfitBaseline('profit-baseline',4.)
a=p.choose(b,0,0,0,None);assert a==1
r['value'][0,2,:,:]=-1e9
assert p.choose(b,0,0,0,None)==a
r['value'][0,2,:,:]=1e9
assert p.choose(b,0,0,1,None)==a
assert p.choose(b,0,-1,1,None)==-1
r['valid'][0,1,:,2]=0
assert p.choose(b,0,0,1,None)==0
assert ProfitBaseline('inherited',4.).choose(b,0,0,1,None)==1
print('PASS: loss forecasts and independent proposal cannot affect the baseline; unavailable Profit preserves original; admission unchanged; inherited route reversible')
