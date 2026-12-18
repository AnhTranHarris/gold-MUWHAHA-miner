"""Engineering receipts: exact source callback digests + stable trading outputs."""
from pathlib import Path
import json, hashlib, statistics, re
D=Path(__file__).resolve().parent
def read(p):return json.loads((D/p).read_text())
def stable(r):return {k:v for k,v in r.items() if k not in ('elapsed_s','r4_code_cache')}
def hashes(t):return {k:(v['calls'],v['sha256']) for k,v in t.items()}
ref=read('restored_reference/receipt.json');tr=hashes(read('restored_reference/source_trace.json'))
trade=(D/'restored_reference/trades.csv').read_bytes()
old=D.parent/'native_v5v7/parity_random30k'
assert hashes(json.loads((old/'source_trace.json').read_text()))==tr
assert (old/'trades.csv').read_bytes()==trade
checks={}
for name in ('record_trace','cache_cold_trace','cache_only_trace','A1','A2','B1','B2','C1','C2'):
    rec=read(name+'/receipt.json');assert stable(rec)==stable(ref),name
    assert (D/name/'trades.csv').read_bytes()==trade,name
    t=D/name/'source_trace.json'
    if t.exists():assert hashes(json.loads(t.read_text()))==tr,name
    checks[name]={'trades_exact':True,'stable_receipt_exact':True,
                  'trace_calls':sum(v[0] for v in tr.values()) if t.exists() else None,
                  'r4_code_cache':rec.get('r4_code_cache')}
runs={}
for name in ('A1','A2','B1','B2','C1','C2'):
    t=read(name+'/timing.json'); l=read(name+'.time')
    r=read(name+'/receipt.json')
    first=next(json.loads(z) for z in (D/(name+'.log')).read_text().splitlines() if z.startswith('{"month": 1, "received": 1025'))
    runs[name]={**t,**l,'first_block_elapsed_s':first['elapsed_s'],'engine_elapsed_s':r['elapsed_s'],'wall_qps':t['quotes']/t['wall_s'],'cpu_qps':t['quotes']/t['cpu_s']}
def aggregate(names):
    runs2=[runs[n] for n in names]
    wall=sum(r['wall_s'] for r in runs2);cpu=sum(r['cpu_s'] for r in runs2);quotes=sum(r['quotes'] for r in runs2)
    return dict(wall_qps=quotes/wall,cpu_qps=quotes/cpu,cpu_to_wall=cpu/wall,
                first_block_mean_s=statistics.mean(r['first_block_elapsed_s'] for r in runs2),
                launch_mean_s=statistics.mean(r['launch_wall_s'] for r in runs2))
base=aggregate(('A1','A2'));combined=aggregate(('B1','B2'));cache=aggregate(('C1','C2'))
for x in (combined,cache):
    x['wall_qps_pct']=100*(x['wall_qps']/base['wall_qps']-1)
    x['cpu_qps_pct']=100*(x['cpu_qps']/base['cpu_qps']-1)
    x['launch_saving_pct']=100*(1-x['launch_mean_s']/base['launch_mean_s'])
    x['first_block_saving_pct']=100*(1-x['first_block_mean_s']/base['first_block_mean_s'])
out={'parent_commit':'0b89722b7452b6c499f5a9fb5fc5a83253463f82',
     'scope':'Same contiguous random 30000 January quotes; speed engineering only. No new training, no population claims.',
     'tape_window':read('restored_reference/random_window.json'),
     'restored_previous_trace_exact':True,'checks':checks,
     'trade_sha256':hashlib.sha256(trade).hexdigest(),'account_entries':ref['entries'],
     'startup_profile':read('startup_profile_summary.json'),'r4_fixture':read('r4_fixture.json'),
     'benchmark_runs':runs,'parent':base,'combined':combined,'cache_only':cache,
     'benchmark_design':'First four serial runs ABBA; cache-only C1/C2 run subsequently, not an interleaved control. Same host and tape; profile and trace tests excluded.',
     'startup_cache_scope':'Cached machine code only; original fresh adaptive owner. No inference output or market data cached.',
     'record_storage_scope':'Same existing source records, no retention extension; C++ blocks preserve ordinal/publication and exact payload.',
     'disposition':'Keep the accepted V5/V7 runtime as parent; candidate promotion requires repeatable whole-runtime improvement. Preserve isolated code-cache and blocks for further research.'}
(D/'qualification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ('parent','combined','cache_only','disposition')},indent=2))
