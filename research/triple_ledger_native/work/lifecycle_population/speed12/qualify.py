"""Time only uninstrumented runs, compare complete journal and receipt."""
from pathlib import Path
import json,hashlib,sys,os,subprocess
D=Path(__file__).resolve().parent;Q=D.parent/'speed12_qc'
def load(name):
    out=Q/name
    points=[json.loads(s) for s in (Q/f'{name}.log').read_text().splitlines() if s.startswith('{')]
    r=json.loads((out/'receipt.json').read_text());r.pop('elapsed_s')
    rate=(points[-1]['received']-points[0]['received'])/(points[-1]['elapsed_s']-points[0]['elapsed_s'])
    st=json.loads((out/'speed12_stats.json').read_text()) if (out/'speed12_stats.json').exists() else {}
    return r,(out/'trades.csv').read_bytes(),dict(warm_quotes_per_second=rate,engine_seconds=points[-1]['elapsed_s'],offers=points[-1]['offers'],settled=points[-1]['closed_trades'],journal_sha256=hashlib.sha256((out/'trades.csv').read_bytes()).hexdigest(),stats=st)
a,j,p=load('parent');out={'parent':p}
for name in ['candidate','parity','refined']:
    r,j2,s=load(name)
    assert r==a and j2==j,f'{name} actual journal or receipt mismatch'
    s['receipt_equal_except_timing']=True;s['trade_journal_equal']=True
    out[name]=s
p=out['parent']['warm_quotes_per_second'];q=out['refined']['warm_quotes_per_second']
par=out['parity']['stats'];assert sum(v['checked'] for v in par['packets'].values())==sum(v['hits'] for v in par['packets'].values())
assert all(v['mismatch']==0 for v in par['packets'].values())
for k in (13,14,15): assert par['state_pack'][f'v{k}_checked']==par['state_pack'][f'v{k}_native']>0
assert par['state_pack']['statefeat_checked']==par['state_pack']['statefeat_calls']
summary=dict(parent_commit='4639c9fbe2780cdce14a90dc6da9ec49d7b321ab',scope='first 30000 chronological Coinexx January quotes; engineering only',runs=out,refined_improvement_pct=(q/p-1)*100,standalone_statefeat_batches=40,standalone_side_checks=1536,selection='retain Speed10 pending reproducible meaningful gain',checkpoint='in-process only; not serialized')
(Q/'qualification.json').write_text(json.dumps(summary,indent=2)+'\n')
(D/'qualification.json').write_text(json.dumps(summary,indent=2)+'\n')
print('parent',p,'refined',q,'gain%',summary['refined_improvement_pct'],'exact packets checked',sum(v['checked'] for v in par['packets'].values()),'geometry',par['state_pack'])
