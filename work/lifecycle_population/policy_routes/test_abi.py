from pathlib import Path
import sys
D=Path(__file__).resolve().parent; W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(W),str(D.parent.parent/'native_profit_baseline/wu02')]
from policy_routes.direct import rows_layout
from v9_source import ROW
from v11_event_source import E
import numpy as np
f=np.load(W/'v11_event_fixture_capture.npz');r=f['r'];e=f['e']
rows_layout(r,ROW);rows_layout(e,E)
wrong=np.concatenate([r,r])
assert wrong.itemsize==108 and ROW.itemsize==112
try:rows_layout(wrong,ROW)
except ValueError:print('PASS native 112-byte row layout accepted; packed 108-byte concatenation rejected; 40-byte event layout accepted')
else:raise AssertionError('invalid layout accepted')
