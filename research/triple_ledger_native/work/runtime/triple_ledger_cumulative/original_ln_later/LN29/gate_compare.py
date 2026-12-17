"""Compare fixed raw-score screen with learned gate at equal added-compute budget on calibration blocks."""
from research import *
q=[];want=0
for m in M:
 b=scores(m);flags,ps,a,leg,hits,old=baselines(m,b);g=np.load(W/f'gate{m:02}.npy',mmap_mode='r');z=calok(b['t'],b['fill'])&((b['mask']&3)>0)&~old;want+=int((z&(g>=json.loads((R/'gate_selected.json').read_text())['threshold'])).sum());q.append(b['p'][z,:4].max(1))
v=np.concatenate(q);th=float(np.quantile(v,1-want/len(v)));rows=[]
for m in M:
 b=scores(m);flags,ps,a,leg,hits,old=baselines(m,b);g=np.load(W/f'gate{m:02}.npy',mmap_mode='r');valid=(b['mask']&3)>0;gate=json.loads((R/'gate_selected.json').read_text())['threshold'];r=b['p'][:,:4].max(1);ft=b['fill'];
 for n,keep in [('parent_pool',old),('raw_equal_budget',old|((r>=th)&valid)),('learned_gate',old|((g>=gate)&valid))]:
  rows.append(dict(month=m,policy=n,candidates=int(keep.sum()),timing=int(timing(ft[keep],a[:,2])),ledger=len(a)))
d=pd.DataFrame(rows);d.to_csv(R/'gate_equal_budget.csv',index=False);(R/'gate_equal_budget.json').write_text(json.dumps(dict(raw_threshold=th,calibration_added_target=want),indent=2));print(d.groupby('policy').sum(numeric_only=True).to_string(),flush=True)
