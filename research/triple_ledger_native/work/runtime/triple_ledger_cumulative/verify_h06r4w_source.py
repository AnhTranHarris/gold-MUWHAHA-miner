"""Replay original chronological sampled policy memory, verify saved requests, scores and fit arguments. No fit."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4w_pretraining import *
from concurrent.futures import ProcessPoolExecutor
RAW=W.parent/'tl_range05_scratch/raw'
def month(m):
 src=MemoryContractSource(RAW/f'month{m:02}.bin',m);a=immutable_npz(D/f'decisions_{m}.npz');qa=pd.read_csv(D/f'qa_{m}.csv');rows=[];cal=[];jobs=coords=paths=checks=0
 for c in CF:
  z,j,cash,known,req=src.evaluate_memory(c);np.testing.assert_array_equal(z['ix'],a[c+'_indices']);paths+=len(z['f'])
  if m>1:np.testing.assert_array_equal(j,a[c+'_memory_choice']);coords+=len(j)
  for k,v in req.items():
   np.testing.assert_array_equal(v,a[c+'_'+k]);coords+=len(v)
   for lat in LAT:rows.append(dict(month=m,config=c,policy=k,lat=lat,**U['score'](src.q,src.gap,z,v,np.ones(len(v),bool),lat)))
  rr=req.get('memory_combined',req['reference']);cv,ck,_=H['grade'](src.q,src.gap,z['f'],z['s'],rr,0);np.testing.assert_array_equal(ck,known);np.testing.assert_array_equal(cv[ck],cash[ck]);corrective=int((known&(z['oracle']>0)&(z['oracle']>cash)).sum());q=qa[qa.config==c].iloc[0];assert int(q.memory_known)==known.sum() and int(q.memory_corrective)==corrective
  if c==CF[0]:
   for i in np.linspace(0,len(cash)-1,100,dtype=int):np.testing.assert_allclose(z['mem'][i],scalar_memory(z['t'],z['dt'],z['s'],z['oracle'],cash,known,i),rtol=1e-6,atol=1e-7);checks+=8
   old=pd.read_csv(D/'memory_qa.csv').query('month==@m').iloc[0];assert old.checks==checks and old.paths==len(cash) and old.actual_known==known.sum() and old.superior_positive==corrective
 score=pd.read_csv(D/f'score_{m}.csv');df=pd.DataFrame(rows);pd.testing.assert_frame_equal(df,score[score.policy.isin(df.policy.unique())].reset_index(drop=True),check_dtype=False)
 if m>1:
  prior=MemoryContractSource(RAW/f'month{m-1:02}.bin',m-1);j=list(src.fold_inputs(prior));jobs=len(j);assert {(x['group'],x['action']) for x in j if x['enabled']}==set(src.bank['memory']);cal=list(src.calibration(prior));old=pd.read_csv(D/f'cal_{m}.csv');pd.testing.assert_frame_equal(pd.DataFrame(cal),old[old['mode']=='memory'].reset_index(drop=True),check_dtype=False)
 return dict(month=m,paths=paths,decision_coordinates=coords,score_rows=len(rows),calibration_rows=len(cal),fit_argument_groups=jobs,scalar_memory_checks=checks)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as pool:rows=list(pool.map(month,range(1,10)))
 r=dict(status='PASS_H06R4W_SOURCE',months=rows,totals={k:sum(x[k] for x in rows) for k in rows[0] if k!='month'},fit_called=False,authority_changed=False);(W/'h06r4w_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
