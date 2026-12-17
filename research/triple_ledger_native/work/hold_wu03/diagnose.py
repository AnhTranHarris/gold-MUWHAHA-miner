"""Use the absolute-maximum shadow label alone, paired with actual settlements.
No alternative trading policy or new forecast. Separate entry failures from
failure to realize a positive target-window opportunity in the chosen side."""
from pathlib import Path
import numpy as np,json,sys
p=Path(sys.argv[1]);z=np.load(p);t=np.load(p.with_name(p.stem+'_absolute_teacher.npz'))['teacher'];o=z['orders'];ix=np.flatnonzero(o[:,14]==1);k=ix//2;u=(t[k,0]>=0)&(t[k,5]>np.iinfo(np.int32).min)&(t[k,7]>np.iinfo(np.int32).min)
ix=ix[u];k=k[u];side=ix%2;pmax=t[k][:,[5,7]];a=o[ix,5];units=o[ix,16];r=np.arange(len(k));own=pmax[r,side];peer=pmax[r,1-side]
raw=Path(__file__).resolve().parents[1]/'runtime/tl_range05_scratch/raw'/f'month{int(p.name[1:3]):02}.bin'
q=np.memmap(raw,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');age=q['t'][o[ix,1]]-q['t'][z['fills'][k]]
def calc(mask):return dict(trades=int(mask.sum()),net_cents=int(a[mask].sum()))
def groups(s):
 loss=(a<0)&s
 return dict(settled=calc(s),losses=calc(loss),
  opposite_only_positive=calc(loss&(own<=0)&(peer>0)),
  chosen_side_positive_available=calc(loss&(own>0)),
  chosen_side_high_dollar_available=calc(loss&(own>=150)),
  chosen_side_profitable_exit_before_15s=calc(loss&(own>0)&(age<15000)),
  chosen_side_high_dollar_exit_before_15s=calc(loss&(own>=150)&(age<15000)),
  neither_side_positive=calc(loss&(own<=0)&(peer<=0)),
  opposite_side_higher_peak=calc(loss&(peer>own)))
res={'target_window_ms':[15000,30000],'teacher':'absolute executable peak net cents per unit only; never input to decisions',
 'matured_settlements':int(len(ix)),'settlements_excluded_unavailable_target_window':int((~u).sum()),
 'all':groups(np.ones(len(ix),bool)),'buy':groups(side==0),'sell':groups(side==1)}
dst=p.with_name(p.stem+'_profit_diagnosis.json');dst.write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
