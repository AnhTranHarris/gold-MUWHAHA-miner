"""Reproduce all original 4E scanner and aggregate outputs in scratch."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4e_source import *
import tempfile,sys
from concurrent.futures import ProcessPoolExecutor
def verify(m):
 with tempfile.TemporaryDirectory(prefix='4e_source_') as d:
  d=Path(d);old=A['D'];A['D']=d
  try:A['main'](m)
  finally:A['D']=old
  for n in (f'atlas_{m}.csv',f'coverage_{m}.csv'):
   assert sha(d/n)==sha(D/n),n
  a=json.loads((d/f'complete_{m}.json').read_text());assert a==json.loads((D/f'complete_{m}.json').read_text());x=pd.read_csv(d/f'atlas_{m}.csv');return dict(month=m,counts=a['counts'],qa_contracts=a['qa_contracts'],eligible=int(x.eligible.sum()),known=int(x.known.sum()),atlas_rows=len(x),hashes=a['files'])
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as e:r=list(e.map(verify,range(1,10)))
 with tempfile.TemporaryDirectory(prefix='4e_transfer_') as d:
  import shutil
  d=Path(d)
  for m in range(1,10):
   for n in (f'atlas_{m}.csv',f'complete_{m}.json'):shutil.copyfile(D/n,d/n)
  old=T['D'];T['D']=d
  try:T['main']()
  finally:T['D']=old
  rows={}
  for n in ('transfer_monthly.csv','transfer_summary.csv','cohort_summary.csv'):
   a=pd.read_csv(D/n);b=pd.read_csv(d/n);pd.testing.assert_frame_equal(a,b,check_exact=True);rows[n]=len(a)
 result=dict(status='PASS_4E_SOURCE',months=r,transfer_rows=rows,fit_called=False,authority_changed=False)
 (W/'h06r4e_source_receipt.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
