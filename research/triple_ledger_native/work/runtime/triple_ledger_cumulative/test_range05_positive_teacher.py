import json,numpy as np
from range05_positive_teacher_connection import PositiveTeacher,RAW,QT,SIDES,TARGET,ROOT
s=PositiveTeacher();counts={}
for m in range(1,10):
 a=s.population(m);counts[m]=[len(a['f']),int((a['ss']==0).sum()),int((a['ss']==1).sum())]
q=np.memmap(RAW/'month01.bin',QT,'r');h=s.history(1,len(q)-1);assert h['complete_history'];jobs=[]
for recipient in SIDES:
 for kind in ('current','phase','bilateral'):
  a=s.bind(recipient,kind,[h],2);x,y,reg=a['fit_arguments'].args;assert y.shape==(len(x),16) and reg==.06;np.testing.assert_array_equal(y[:,0],h['ss']==recipient[1]);np.testing.assert_array_equal(y[:,1:],(h['ss'][:,None]==recipient[1])&(h['sv'][:,None]>=TARGET));jobs.append(dict(recipient=recipient,kind=kind,rows=len(x),width=x.shape[1],target_width=16));assert not x.flags.writeable
try:s.bind((0,0),'current',[h],1)
except ValueError:pass
else:raise AssertionError('future source accepted')
receipt=dict(status='PASS_ORIGINAL_POSITIVE_TEACHER_BINDINGS',counts=counts,source_rows=sum(c[0] for c in counts.values()),jobs=jobs,fit_called=False,scope='nine original oracle populations, complete January geometry and February original solver bindings; historical reference only; no account settlement or new forecast')
(ROOT/'range05_positive_teacher_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt),flush=True)
