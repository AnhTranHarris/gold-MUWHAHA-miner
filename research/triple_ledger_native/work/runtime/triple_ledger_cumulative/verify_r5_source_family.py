"""Focused original January source-contract witness (no normal equations)."""
import json,subprocess,tempfile
from pathlib import Path
import numpy as np,pandas as pd
from r5_family_connection import Family,bind_fit
from r5_fit_contract import DT,QT
from r34_source import original_functions,target
W=Path(__file__).resolve().parent
source=W.parent/'tl_range05_scratch/raw/month01.bin'
q=np.fromfile(source,QT,count=35116)
df=pd.read_csv(W/'original_v2/AOVL30_reference_01.csv.gz');df=df[(df.f>=1)&(df.f<len(q))].copy();df=df[q['t'][-1]>df.t+30000].copy()
assert np.array_equal(q['t'][df.f-1],df.decision_t) and np.array_equal(q['t'][df.f],df.t)
a=np.zeros(len(df),dtype=[('f','<i4'),('kind','<i4'),('id','<i8')]);a['f']=df.f;a['id']=df.original_row
with tempfile.TemporaryDirectory() as d:
 d=Path(d);exe=d/'scan';q.tofile(d/'q.bin');a.tofile(d/'a.bin');subprocess.run(['g++','-O3','-std=c++17',str(W/'original_v2/scan.cpp'),'-o',str(exe)],check=True);subprocess.run([str(exe),str(d/'q.bin'),str(d/'a.bin'),str(d/'r.bin')],check=True);r=np.fromfile(d/'r.bin',DT)
r=r[q['t'][-1]>r['t']+30000];ref=r[r['kind']==0]
np.testing.assert_array_equal(ref['id'],df.original_row);np.testing.assert_array_equal(ref['y'][:,:,0],df[['buy_peak_cents','sell_peak_cents']].to_numpy('f4'));np.testing.assert_array_equal(ref['complete'],df.complete);np.testing.assert_array_equal(ref['gap'],df.gap_ms)
actual=original_functions(W/'original_v2/grade.py',{'actual'})['actual'];net,ex=actual(q['t'],q['b'],q['a'],r['f'],target(r['x']))
family=Family();result={}
for name,extended,lifecycle in [('R5A',False,False),('R5B',True,False),('R5E',True,True)]:
 batches=family.source_batches(r,q,df,net,extended,lifecycle);args=bind_fit(batches,lifecycle)
 result[name]={'batches':len(batches),'rows':sum(len(b.Y) for b in batches),'populations':sorted(set(b.population for b in batches)),'features':sorted(set(b.X.shape[1] for b in batches)),'targets':sorted(set(1 if b.Y.ndim==1 else b.Y.shape[1] for b in batches))}
 assert len(batches)==(16 if lifecycle else 8)
receipt=dict(quote_prefix=len(q),source_reference_rows=len(ref),original_probe_rows=int((r['kind']>0).sum()),original_contracts=result,fit_called=False,authority_changed=False)
(W/'r5_family_source_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt),flush=True)
