"""Verify original 4A fit and calibration contracts and 4C active decisions."""
from h06r4c_pretraining import *
raw=W.parent/'tl_range05_scratch/raw'
s=H06R4CSource(raw/'month04.bin',4);data=s.fit_data(5);jobs=[]
for j in s.original_fit_inputs(5,data):
    assert len(j['x'])==len(j['y'])==len(j['fill'])==len(j['event']);assert np.all(s.q['t'][j['fill']]+30000<j['split_ms']);assert np.all(j['event']>j['fill']);assert j['enabled']==(len(j['y'])>=100)
    jobs.append(dict(mode=j['mode'],group=j['group'],action=j['action'],n=len(j['y']),width=j['x'].shape[1],enabled=j['enabled']))
assert len(jobs)==240
memory=[]
for m in s.original_memory_inputs(5,data):
    a,v,b,c=[m[k] for k in ('actual','now','superior_positive','superior_actual')];assert np.all(b>0) and np.all(b>c);memory.append([len(a),int(a.sum()),int((a>0).sum()),len(b),int((b-c).sum()),int((v-a).sum())])
np.testing.assert_array_equal(np.asarray(memory).reshape(6,6,6),immutable_npz(A/'models_5.npz')['memory'])
cal=pd.DataFrame(s.calibration_inputs(5,data));pd.testing.assert_frame_equal(cal,pd.read_csv(A/'cal_5.csv'),check_dtype=False);assert len(cal)==125
print('240 fit arguments, 36 memory cells, 125 original calibration rows',flush=True)
s=H06R4CSource(raw/'month05.bin',5);count={c:s.replay(c,100000,lambda r:None,anchors=set()) for c in CONFIGS};assert sum(x['archived_harvest_decisions'] for x in count.values())>0
changed=0
for c in CONFIGS:
    f,side,r=s.schedule(c);arch=immutable_npz(K/'decisions_5.npz')[c];changed+=int(((arch!=r)&(f<90000)).sum())
assert changed>0
result=dict(status='PASS',fit_jobs=jobs,memory_cells=36,calibration_rows=len(cal),active_quote_prefix=100000,active_decisions=count,active_changes=changed,fit_called=False)
(W/'h06r4c_historical_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='fit_jobs'}),flush=True)
