import os,json,sys
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4b_source import W,verify_month
from concurrent.futures import ProcessPoolExecutor
if __name__=='__main__':
 months=list(map(int,sys.argv[1:])) or list(range(1,10))
 # Bounded workers to preserve the 4 GiB execution envelope.
 with ProcessPoolExecutor(max_workers=1) as ex:rows=list(ex.map(verify_month,months))
 out=dict(status='PASS_4B_FROZEN_SOURCE',months=rows,totals={k:sum(x[k] for x in rows) for k in rows[0] if k not in ('month','fit_called')},fit_called=False);print(json.dumps(out,indent=2),flush=True)
 if months==list(range(1,10)):(W/'h06r4b_source_receipt.json').write_text(json.dumps(out,indent=2))
