"""Execute original 4S main unchanged into scratch, compare all outputs."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4s_pretraining import *
from concurrent.futures import ProcessPoolExecutor
from h02_reference_connection import freeze
import tempfile
raw=W.parent/'tl_range05_scratch/raw'
def month(m):
    ec=EconomicSource(RaceSource(raw/f'month{m:02}.bin',m));ts=TransferSource(ec)
    with tempfile.TemporaryDirectory(prefix='tl4s_') as tmp:
        b=Path(tmp);d=b/'H06R4S';d.mkdir();(b/'H06R4R').symlink_to(R4,target_is_directory=True);(b/'H06R4C').symlink_to(W/'original_h06r_cycle4c',target_is_directory=True)
        h=SimpleNamespace(raw=lambda month:ec.q,load_entries=freeze.load_entries,sha=sha)
        mod=original_defs(S4/'run.py',('build','main'),(),dict(np=np,pd=pd,json=json,D=d,B=b,r4=SimpleNamespace(**R),q4=SimpleNamespace(scan=scan),h=h,f4=f4,CF=CONFIGS,LAT=LAT))
        mod['main'](m)
        for name in ('score','qa'):pd.testing.assert_frame_equal(pd.read_csv(d/f'{name}_{m}.csv'),pd.read_csv(S4/f'{name}_{m}.csv'),check_dtype=False)
        aa=immutable_npz(d/f'changes_{m}.npz');bb=immutable_npz(S4/f'changes_{m}.npz');assert set(aa)==set(bb)
        for k in aa:np.testing.assert_array_equal(aa[k],bb[k])
        # Independently exercise the connected source recipient on each original schedule.
        for c in CONFIGS:
            f,s,r,_,_=ec.race.population(c);ix=np.arange(min(2048,len(f)));x=ts.requests(c,f[ix],s[ix],r[ix],ix,len(ec.q))
            for k,v in x.items():
                expected=r[ix].copy();ki=c+'_'+k+'_index';kr=c+'_'+k+'_request'
                if ki in bb:
                    mask=bb[ki]<len(ix);expected[bb[ki][mask]]=bb[kr][mask]
                np.testing.assert_array_equal(v,expected)
        qa=pd.read_csv(d/f'qa_{m}.csv');return dict(month=m,paths=int(qa.paths.sum()),events=int(qa.events.sum()),parity=int(qa.parity.sum()),prefix=int(qa.prefix.sum()),score_rows=len(pd.read_csv(d/f'score_{m}.csv')),sparse_arrays=len(aa))
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:rows=list(pool.map(month,range(1,10)))
    out=dict(status='PASS_H06R4S_ORIGINAL_FULL_POPULATION',months=rows,totals={k:sum(r[k] for r in rows) for k in rows[0] if k!='month'},fit_called=False,authority_changed=False)
    (W/'h06r4s_source_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
