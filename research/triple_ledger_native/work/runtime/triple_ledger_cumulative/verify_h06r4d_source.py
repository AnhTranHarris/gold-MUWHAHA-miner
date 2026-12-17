import os,sys,json
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4d_source import W,verify_month
if __name__=='__main__':
 rows=[]
 for m in (list(map(int,sys.argv[1:])) if len(sys.argv)>1 else range(1,10)):
  r=verify_month(m);rows.append(r);print(r,flush=True)
 if [r['month'] for r in rows]==list(range(1,10)):(W/'h06r4d_source_receipt.json').write_text(json.dumps(dict(status='PASS_4D_FROZEN_SOURCE',months=rows,fit_called=False,authority_changed=False),indent=2)+'\n')
