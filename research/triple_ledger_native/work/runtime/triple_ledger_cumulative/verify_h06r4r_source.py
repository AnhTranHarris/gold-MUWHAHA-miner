"""Reproduce every archived frozen 4R sample and calibration, no fitting."""
from h06r4r_pretraining import *
from pathlib import Path
raw=W.parent/'tl_range05_scratch/raw';previous=None;rows=[];folds=[]
for m in range(1,10):
    cur=EconomicSource(RaceSource(raw/f'month{m:02}.bin',m));r=cur.check_samples();rows.append(r);print(r,flush=True)
    ss,_=cur.sample('source');assert len(ss['f'])==2000;assert np.all((ss['g']//3)==ss['s'][ss['i']]);assert hazard_targets(ss).shape==(len(ss['i']),54)
    if previous is not None:
        ca=pd.DataFrame(list(cur.calibration_rows(previous)));pd.testing.assert_frame_equal(ca,pd.read_csv(R4/f'cal_{m}.csv'),check_dtype=False)
        jobs=list(cur.fold_inputs(previous));assert len(jobs)==36;assert sum(j['mode']=='hazard' for j in jobs)==12
        for j in jobs:
            assert j['x'].shape[0]==j['y'].shape[0];assert j['ridge_diagonal']==max(10,len(j['y'])*.004);assert j['enabled']==(len(j['y'])>=80);assert not j['x'].flags.writeable
        f=dict(month=m,calibration_rows=len(ca),argument_groups=len(jobs),source_events=len(ss['i']),hazard_coordinates=sum(j['y'].size for j in jobs if j['mode']=='hazard'),economic_targets=sum(j['y'].size for j in jobs if j['mode']!='hazard'));folds.append(f);print(f,flush=True)
    previous=cur
out=dict(status='PASS_H06R4R_ORIGINAL_FROZEN_SOURCE',months=rows,folds=folds,fit_called=False)
(W/'h06r4r_source_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
