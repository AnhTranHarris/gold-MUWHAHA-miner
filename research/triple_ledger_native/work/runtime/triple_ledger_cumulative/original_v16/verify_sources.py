import numpy as np,pandas as pd
from pathlib import Path
O=Path(__file__).resolve().parent; T=Path('/tmp/aovl16');r=[]
for m in range(1,10):
 with np.load(T/f'input{m}.npz') as z:
  y=np.fromfile(T/f'y{m}.bin','i4').reshape(-1,5);x=np.fromfile(T/f'x{m}.bin','f4').reshape(-1,140);i=z['receipt_i'];s=z['receipt_side'];v=z['receipt_v']>0
  assert np.array_equal(y[i,0]>0,v);assert np.array_equal(y[i[v],1+s[v]],z['receipt_y'][v]);e=v&(z['receipt_e']>=0);assert np.array_equal(y[i[e],3+s[e]],z['receipt_e'][e]);assert np.isfinite(x).all();r.append(dict(month=m,n=len(y),strict=int(y[:,0].sum()),receipt=len(i),strict_receipt=int(v.sum()),exit=int(e.sum())))
pd.DataFrame(r).to_csv(O/'source_receipt.csv',index=False)
