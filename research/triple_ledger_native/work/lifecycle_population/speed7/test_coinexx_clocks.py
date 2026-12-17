"""Use existing Coinexx native offer/quote clocks for engineering QC.
Probabilities and labels are generated deliberately; no historical trade
performance, fit or population coverage is inferred from this test."""
from pathlib import Path
import json,sys
import numpy as np
from maturity_online import MaturityOnline
from test_maturity import original_and_step,generate,inputs,Prior
work=Path(sys.argv[1]);root=work/'runtime/triple_ledger_cumulative/original_v5'
qroot=work/'runtime/tl_range05_scratch/raw'
dtype=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
out={}
for m in (1,2,6,7):
    p=next((work/'native_profit_baseline').glob(f'm{m:02d}_???????_profit-baseline_4.0_fast/received'))
    rows=[]
    for f in sorted(p.glob('offer*.npz')):
        with np.load(f) as archive:rows.append(archive['meta'][:,:3])
        if sum(map(len,rows))>=160:break
    meta=np.concatenate(rows)[:160];assert len(meta)==160
    q=np.memmap(qroot/f'month{m:02d}.bin',dtype=dtype,mode='r')
    ords=meta[:,1];dt=meta[:,2]
    np.testing.assert_array_equal(q['t'][ords],dt)
    t=q['t'][ords+1].copy()
    d=generate(len(dt),719+m);d['dt']=dt.copy();d['t']=t
    # Synthetic target released on the first real quote at/after 30s.
    ready=np.searchsorted(q['t'],t+30000)
    d['available']=q['t'][ready].copy()
    month={}
    for kind in ('global','local'):
        old,step=original_and_step(root,kind);new=MaturityOnline(old,kind,step);prior=Prior(old,kind,step)
        values=0
        for n in range(1,len(dt)+1):
            a=inputs(d,n,kind);ref=old(*a)
            np.testing.assert_array_equal(new(*a),ref);np.testing.assert_array_equal(prior(*a),ref);values+=ref.size
        month[kind]=dict(identical_output_values=values,prior=dict(prior.stats),candidate=dict(new.stats))
    out[str(m)]=month
print(json.dumps(dict(scope='640 archived native offer clocks matched against original Coinexx tapes, generated predictions and labels only',months=out),indent=2))
