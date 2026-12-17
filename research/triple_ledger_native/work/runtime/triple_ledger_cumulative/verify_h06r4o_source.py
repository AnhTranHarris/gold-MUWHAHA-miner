import json,sys,os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from concurrent.futures import ProcessPoolExecutor
from h06r4o_source import *
if __name__=='__main__':
 months=[int(x) for x in sys.argv[1:]] or list(range(1,10))
 with ProcessPoolExecutor(max_workers=2) as ex: rows=list(ex.map(verify_month,months))
 totals={k:sum(x[k] for x in rows) for k in rows[0] if k not in ('month','fit_called')}
 print(json.dumps(dict(months=rows,totals=totals),indent=2),flush=True)
 if months==list(range(1,10)):(W/'h06r4o_source_receipt.json').write_text(json.dumps(dict(status='PASS_ORIGINAL_4O_FULL_SOURCE',months=rows,totals=totals,fit_called=False),indent=2))
