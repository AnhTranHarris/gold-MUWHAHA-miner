"""Execute original frozen 4X main in separate scratch outputs, compare all outputs."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4x_pretraining import *
from concurrent.futures import ProcessPoolExecutor
RAW=W.parent/'tl_range05_scratch/raw'; SCR=W.parent/'h06r4x_verify';SCR.mkdir(exist_ok=True)
# Original source main is invoked unchanged. Only read-only source paths and output directory are bound.
def month(m):
 src=FullContractSource(RAW/f'month{m:02}.bin',m);out=SCR/str(m);out.mkdir(exist_ok=True)
 uu=SimpleNamespace(**dict(U,CF=CF,LAT=LAT,ptr=ptr,h=h));hh=SimpleNamespace(raw=lambda month:src.q if month==m else (_ for _ in ()).throw(ValueError('wrong month')),load_entries=freeze.load_entries,grade=H['grade'],sha=sha)
 defs=original_defs(X4/'run.py',('equity','main'),(),dict(np=np,pd=pd,json=json,L=XL,ptr=ptr,h=hh,u=uu,CF=CF,LAT=LAT,B=D.parent,D=out));defs['main'](m)
 for name in ('score','qa','equity'):
  pd.testing.assert_frame_equal(pd.read_csv(out/f'{name}_{m}.csv'),pd.read_csv(X4/f'{name}_{m}.csv'),check_dtype=False)
 a=immutable_npz(out/f'changes_{m}.npz');b=immutable_npz(X4/f'changes_{m}.npz');assert set(a)==set(b)
 for k in a:np.testing.assert_array_equal(a[k],b[k])
 qa=pd.read_csv(out/f'qa_{m}.csv');eq=pd.read_csv(out/f'equity_{m}.csv');sc=pd.read_csv(out/f'score_{m}.csv');r=dict(month=m,paths=int(qa.n.sum()),eligible_events=int(qa.events.sum()),sample_parity=int(qa.sample_parity.sum()),score_rows=len(sc),equity_rows=len(eq),changed_array_coordinates=sum(v.size for v in a.values()));print('VERIFIED',r,flush=True);return r
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as pool:rows=list(pool.map(month,range(1,10)))
 r=dict(status='PASS_H06R4X_SOURCE',months=rows,totals={k:sum(x[k] for x in rows) for k in rows[0] if k!='month'},fit_called=False,authority_changed=False);(W/'h06r4x_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
