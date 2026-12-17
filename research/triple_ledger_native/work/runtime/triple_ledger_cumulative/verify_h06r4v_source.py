"""Original frozen 4V ledger inference, teacher and prior-fold contracts. No training."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4v_pretraining import *
from concurrent.futures import ProcessPoolExecutor
RAW=W.parent/'tl_range05_scratch/raw'
def month(m):
    src=LedgerContractSource(RAW/f'month{m:02}.bin',m);a=immutable_npz(D/f'decisions_{m}.npz');rows=[];cal=[];jobs=teacherjobs=enabled_teacher=coords=paths=0
    for c in CF:
        z=src.sample(c);np.testing.assert_array_equal(z['ix'],a[c+'_indices']);np.testing.assert_array_equal(z['r'],a[c+'_reference']);paths+=len(z['f']);coords+=len(z['f']);req={'reference':z['r']}
        if m>1:
            r,j=src.evaluate(z);np.testing.assert_array_equal(j,a[c+'_ledger_choice']);coords+=len(j);req.update(r)
            for k,v in r.items():np.testing.assert_array_equal(v,a[c+'_'+k]);coords+=len(v)
        for k,v in req.items():
            for lat in LAT:rows.append(dict(month=m,config=c,policy=k,lat=lat,**U['score'](src.q,src.gap,z,v,np.ones(len(v),bool),lat)))
    score=pd.read_csv(D/f'score_{m}.csv');df=pd.DataFrame(rows);pd.testing.assert_frame_equal(df,score[score['policy'].isin(df.policy.unique())].reset_index(drop=True),check_dtype=False)
    if m>1:
        prior=LedgerContractSource(RAW/f'month{m-1:02}.bin',m-1);j=list(src.fold_inputs(prior));jobs=len(j);assert {(x['group'],x['action']) for x in j if x['enabled']}==set(src.bank['ledger']);cal=list(src.calibration(prior));old=pd.read_csv(D/f'cal_{m}.csv');pd.testing.assert_frame_equal(pd.DataFrame(cal),old[old['mode']=='ledger'].reset_index(drop=True),check_dtype=False)
    if m>2:
        older=LedgerContractSource(RAW/f'month{m-2:02}.bin',m-2);j=list(src.teacher_inputs(older));teacherjobs=len(j);enabled_teacher=sum(x['enabled'] for x in j);assert {(x['group'],x['action']) for x in j if x['enabled']}==set(src.teacher_bank)
    else:assert not src.teacher_bank
    return dict(month=m,paths=paths,decision_coordinates=coords,score_rows=len(rows),calibration_rows=len(cal),fit_argument_groups=jobs,teacher_argument_groups=teacherjobs,enabled_teacher_groups=enabled_teacher)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:rows=list(pool.map(month,range(1,10)))
    r=dict(status='PASS_H06R4V_SOURCE',months=rows,totals={k:sum(x[k] for x in rows) for k in rows[0] if k!='month'},fit_called=False,authority_changed=False)
    (W/'h06r4v_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
