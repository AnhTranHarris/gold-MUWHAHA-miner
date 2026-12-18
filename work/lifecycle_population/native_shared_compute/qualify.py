"""Exact outputs first, then measured performance; no trade-performance claims."""
from pathlib import Path
import json,hashlib,statistics
import numpy as np
D=Path(__file__).resolve().parent
def read(path):return json.loads(Path(path).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def arrays(a,b):
    with np.load(a,allow_pickle=False) as x,np.load(b,allow_pickle=False) as y:
        assert set(x.files)==set(y.files)
        out={}
        for k in x.files:
            u,v=x[k],y[k]
            assert u.dtype==v.dtype and u.shape==v.shape and u.tobytes()==v.tobytes(),(a,k)
            out[k]={'dtype':str(u.dtype),'shape':list(u.shape),'sha256':sha(u.tobytes())}
        return out
a=D/'connected_reference';b=D/'connected_candidate';stem='m08_30000_protected_1024'
ar=read(a/(stem+'.json'));br=read(b/(stem+'.json'))
assert {k:v for k,v in ar.items() if k!='elapsed_s'}=={k:v for k,v in br.items() if k not in ('elapsed_s','shared_hold_compute')}
out_arrays=arrays(a/(stem+'.npz'),b/(stem+'.npz'))
p=a/'m08_30000_menus';q=b/p.name;names=sorted(f.name for f in p.glob('*.npz'))
assert names==sorted(f.name for f in q.glob('*.npz'))
menus={n:arrays(p/n,q/n) for n in names}
connected={'scope':'Older connected August research runner, same fixed source/configuration within this pair; not approved January speed runtime and not new trade-performance baseline.',
           'quotes':30000,'offers':ar['offers'],'entries':ar['entries'],
           'reference_s':ar['elapsed_s'],'candidate_s':br['elapsed_s'],
           'reference_qps':30000/ar['elapsed_s'],'candidate_qps':30000/br['elapsed_s'],
           'wall_pct':100*(ar['elapsed_s']/br['elapsed_s']-1),
           'stable_receipt_exact':True,'arrays':out_arrays,'virtual_menu_blocks':menus,
           'recipient_deliveries':ar['ln']['original_lifecycle_recipients']['menu_deliveries'],'hold_counts':ar['ln']['hold']['counts'],
           'protection_counts':ar['ln']['protected']['protection_counts'],'candidate_stats':br['shared_hold_compute']}
# Entry candidate: exact all source callback digests and actual trades on same chronological window.
r=D.parent/'native_v5v7/parity_random30k';t=D/'entry_trace'
def trace(p):return {k:(v['calls'],v['sha256']) for k,v in read(p/'source_trace.json').items()}
assert trace(r)==trace(t)
assert (r/'trades.csv').read_bytes()==(t/'trades.csv').read_bytes()
rt=read(r/'receipt.json');tt=read(t/'receipt.json')
exclude={'elapsed_s','native_dispatch','native_v5v7','v18_shared_packet'}
assert {k:v for k,v in rt.items() if k not in exclude}=={k:v for k,v in tt.items() if k not in exclude}
# The archived reference enabled independent V5/V7 parity checks which
# incremented diagnostic helper counters not required by the clean timed runs.
for key in ('banks','heads','strided'):
 assert rt['native_dispatch']['native'][key]==tt['native_dispatch']['native'][key]
runs={}
for label in ('entryA1','entryB1','entryB2','entryA2'):
 p=D/label
 assert (p/'trades.csv').read_bytes()==(r/'trades.csv').read_bytes()
 rr=read(p/'receipt.json')
 assert {k:v for k,v in rr.items() if k not in exclude}=={k:v for k,v in rt.items() if k not in exclude}
 z=read(p/'timing.json');z.update(read(D/(label+'.time')))
 z['wall_qps']=z['quotes']/z['wall_s'];z['cpu_qps']=z['quotes']/z['cpu_s']
 runs[label]=z
def agg(names):
    x=[runs[n] for n in names];n=sum(t['quotes'] for t in x);w=sum(t['wall_s'] for t in x);c=sum(t['cpu_s'] for t in x)
    return dict(wall_qps=n/w,cpu_qps=n/c,cpu_wall=c/w,launch_mean_s=statistics.mean(t['launch_wall_s'] for t in x))
parent=agg(('entryA1','entryA2'));candidate=agg(('entryB1','entryB2'))
entry={'scope':'January randomized entry-dominant speed engineering; no full downstream claim.',
       'window':read(t/'random_window.json'),'callback_digests_exact':sum(v[0] for v in trace(t).values()),
       'trade_sha256':sha((t/'trades.csv').read_bytes()),'candidate_packet_checks':tt['v18_shared_packet'],
       'runs':runs,'approved':parent,'candidate':candidate,
       'wall_qps_pct':100*(candidate['wall_qps']/parent['wall_qps']-1),
       'launch_savings_pct':100*(1-candidate['launch_mean_s']/parent['launch_mean_s'])}
out={'parent_commit':'0b89722b7452b6c499f5a9fb5fc5a83253463f82',
     'fixture':read(D/'fixture.json'),'v18_fixture':read(D/'v18_fixture.json'),'connected':connected,'entry':entry,
     'scope_gap':'January accepted launch explicitly configures null Advanced Hold mode 0. First original HFT07/09 frozen models are month 2. Protected monthly runner source also exists, but its distinct hold_wu04/05 dependencies and engine binary are not present after recovery. No substitution of future-trained January models.',
     'disposition':'No promotion based on isolated microbenchmarks alone. Keep existing approved V5/V7 entry build intact; preserve the downstream and V18 experiments independently.'}
(D/'qualification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'connected':{k:v for k,v in connected.items() if k not in ('arrays','virtual_menu_blocks')},'entry':{k:v for k,v in entry.items() if k not in ('runs','window')}},indent=2))
