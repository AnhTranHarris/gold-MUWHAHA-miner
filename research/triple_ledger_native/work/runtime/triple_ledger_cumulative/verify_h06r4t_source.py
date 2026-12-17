"""Run original 4T trace generator in scratch and compare every stored array."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4t_pretraining import *
from concurrent.futures import ProcessPoolExecutor
import tempfile
RAW=W.parent/'tl_range05_scratch/raw'
def month(m):
    q=H06R4CSource(RAW/f'month{m:02}.bin',m).q
    with tempfile.TemporaryDirectory(prefix='tl4t_') as tmp:
        b=Path(tmp);d=b/'H06R4T';d.mkdir();(b/'H06R4P').symlink_to(R99,target_is_directory=True)
        h=SimpleNamespace(raw=lambda _:q,load_entries=freeze.load_entries,sha=sha)
        mod=original_defs(D/'trace.py',('decode','run'),(),dict(np=np,json=json,D=d,B=b,V=V,P=P,L=L,ptr=ptr,h=h,**{k:F[k] for k in ('basis','quality','adv','scorepack','apply')}));mod['run'](m)
        a=immutable_npz(d/f'trace_{m}.npz');z=immutable_npz(D/f'trace_{m}.npz');assert set(a)==set(z);n=0;err=0.
        for k,x in a.items():
            if x.dtype.kind=='f':
                np.testing.assert_array_equal(np.isnan(x),np.isnan(z[k]));np.testing.assert_array_equal(np.isinf(x),np.isinf(z[k]));np.testing.assert_allclose(x,z[k],rtol=3e-6,atol=3e-6,equal_nan=True);mask=np.isfinite(x);err=max(err,float(np.max(np.abs(x[mask]-z[k][mask]))) if mask.any() else 0.)
            else:np.testing.assert_array_equal(x,z[k])
            n+=x.size
        row=json.loads((d/f'complete_{m}.json').read_text());old=json.loads((D/f'complete_{m}.json').read_text());assert {k:v for k,v in row.items() if k!='trace_sha'}=={k:v for k,v in old.items() if k!='trace_sha'}
        return dict(month=m,selected=row['selected'],fallback_r99=row['fallback_r99'],prefix=row['prefix'],switched=row['switched'],coordinates=n,max_abs_error=err)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as ex:rows=list(ex.map(month,range(1,10)))
    r=dict(status='PASS_H06R4T_ORIGINAL_TRACE',months=rows,totals={k:sum(x[k] for x in rows) for k in ('selected','fallback_r99','prefix','switched','coordinates')},max_abs_error=max(x['max_abs_error'] for x in rows),fit_called=False,authority_changed=False)
    (W/'h06r4t_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
