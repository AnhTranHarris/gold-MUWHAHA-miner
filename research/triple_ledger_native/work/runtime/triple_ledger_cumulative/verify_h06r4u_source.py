"""4U frozen fixed/adaptive contract verification, original masks and source menus. No fit."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4u_pretraining import *
from concurrent.futures import ProcessPoolExecutor
RAW=W.parent/'tl_range05_scratch/raw'
def month(m):
    src=ContractSource(RAW/f'month{m:02}.bin',m);teaching=src.sample('source');a=immutable_npz(D/f'decisions_{m}.npz');checks=prefix=paths=events=coords=score_count=0;rows=[];cal=[];jobs=0;eligible_jobs=0
    for c in CF:
        z=src.sample(c);np.testing.assert_array_equal(z['ix'],a[c+'_indices']);np.testing.assert_array_equal(z['r'],a[c+'_reference']);coords+=len(z['r']);req={'reference':z['r']}
        n,p=U['qa'](src.q,src.gap,z);checks+=n;prefix+=p;paths+=len(z['f']);events+=int((z['o']>0).sum());qrow=pd.read_csv(D/f'qa_{m}.csv').query('config == @c').iloc[0];assert (len(z['f']),int((z['o']>0).sum()),n,p)==tuple(qrow[['paths','eligible','contract_checks','prefix']])
        if m>1:
            for mode in MODES:
                rr,j=src.evaluate(z,mode);np.testing.assert_array_equal(j,a[c+'_'+mode+'_choice']);coords+=len(j);req.update(rr)
                for k,v in rr.items():np.testing.assert_array_equal(v,a[c+'_'+k]);coords+=len(v)
        for k,v in req.items():
            for lat in LAT:rows.append(dict(month=m,config=c,policy=k,lat=lat,**U['score'](src.q,src.gap,z,v,np.ones(len(v),bool),lat)))
    score=pd.read_csv(D/f'score_{m}.csv');df=pd.DataFrame(rows);want=score[score['policy'].isin(df.policy.unique())].reset_index(drop=True);pd.testing.assert_frame_equal(df,want,check_dtype=False)
    if m>1:
        prior=ContractSource(RAW/f'month{m-1:02}.bin',m-1)
        for mode in MODES:
            j=list(src.fold_inputs(prior,mode));jobs+=len(j);eligible_jobs+=sum(x['enabled'] for x in j);assert {(x['group'],x['action']) for x in j if x['enabled']}==set(src.bank[mode]);cal.extend(src.calibration(prior,mode))
        old=pd.read_csv(D/f'cal_{m}.csv');pd.testing.assert_frame_equal(pd.DataFrame(cal),old[old['mode'].isin(MODES)].reset_index(drop=True),check_dtype=False)
    return dict(month=m,paths=paths,eligible=events,source_teaching_paths=len(teaching['f']),contract_checks=checks,prefix_coordinates=prefix,decision_coordinates=coords,score_rows=len(rows),calibration_rows=len(cal),fit_argument_groups=jobs,enabled_groups=eligible_jobs)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:rows=list(pool.map(month,range(1,10)))
    r=dict(status='PASS_H06R4U_SOURCE',months=rows,totals={k:sum(x[k] for x in rows) for k in rows[0] if k!='month'},fit_called=False,authority_changed=False)
    (W/'h06r4u_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
