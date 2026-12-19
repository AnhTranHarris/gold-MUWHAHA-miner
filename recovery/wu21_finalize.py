"""Summarize protected matched timings, exact parity, and bounded report reuse."""
import json,csv,hashlib
from pathlib import Path
W=Path('work/lifecycle_population/warm_lifecycle');R=Path('recovery')
names=('wu21_control','wu21_combined','wu21_control_repeat','wu21_combined_repeat','wu21_packet_only','wu21_codec_only','wu21_verify','wu21_packet_repeat')
runs={}
for name in names:
    p=W/name
    if not (p/'receipt.json').is_file() or not (R/f'{name}.time').is_file():continue
    r=json.loads((p/'receipt.json').read_text())
    ts=[float(x) for x in (R/f'{name}.time').read_text().split()];assert len(ts)==3
    checkpoints=[json.loads(s) for s in (R/f'{name}.log').read_text().splitlines() if s.startswith('{')]
    par=json.loads((p/'parity.json').read_text()) if (p/'parity.json').is_file() else {}
    exact=name=='wu21_control' or all(par.get(k) is True for k in ('trades_exact','all_lifecycle_receipts_exact','canonical_hft_receipts_exact')) and par.get('native_arrays_exact')==17
    rows=list(csv.DictReader((p/'trades.csv').open()))
    runs[name]=dict(quotes=r['quotes'],month=r['month'],whole_qps=r['quotes']/ts[0],whole_wall_s=ts[0],cpu_s=sum(ts[1:]),
        tail_qps=(checkpoints[-1]['received']-checkpoints[0]['received'])/(checkpoints[-1]['elapsed_s']-checkpoints[0]['elapsed_s']),
        engine_wall_s=r['elapsed_s'],offers=r['offers'],entries=r['entries'],settled_trades=len(rows),exact_parity=exact,
        observer_packet=r.get('observer_packet'),mature_codec=r.get('mature_codec'),parity=par if par else None)
a=list(csv.DictReader((W/'wu21_control/trades.csv').open()))
b=[x for x in csv.DictReader((W/'wu20_mature_profile/trades.csv').open()) if int(x['exit_ordinal'])<45000]
assert a==b
def gate(ns):
    controls=('wu21_control','wu21_control_repeat')
    return all(n in runs and runs[n]['exact_parity'] for n in (*ns,*controls)) and all(runs[n][k]>runs[c][k] for n in ns for c in controls for k in ('whole_qps','tail_qps'))
fixture=[json.loads(x) for x in (R/'wu21_fixture.log').read_text().splitlines() if x.startswith('{')]
data=dict(work_unit=21,reference='WU16 approved',month=4,quote_count=45000,fixture=fixture[-1]['summary'],runs=runs,restored_common_trade_prefix=len(a),combined_gate=gate(('wu21_combined','wu21_combined_repeat')),approved='WU16')
if (R/'wu21_codec_fixture.json').is_file():data['codec_fixture']=json.loads((R/'wu21_codec_fixture.json').read_text())
data['packet_gate']=gate(('wu21_packet_only','wu21_packet_repeat'))
if (R/'wu21_codec_tiny_fixture.json').is_file():data['codec_tiny_fixture']=json.loads((R/'wu21_codec_tiny_fixture.json').read_text())
if data['combined_gate']:data['approved']='WU21 combined'
elif data['packet_gate']:data['approved']='WU21 packet only'
(W/'QC_20261218_WU21.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps({n:{k:r[k] for k in ('whole_qps','tail_qps','entries','settled_trades','exact_parity','observer_packet','mature_codec')} for n,r in runs.items()},indent=2))
