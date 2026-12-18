"""Exact output and causality checks, paired full-engine timings only."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def read(name):return json.loads((D/name).read_text())
def stable(r):return {k:v for k,v in r.items() if k not in ('elapsed_s','native_source_packets','native_dispatch')}
def sha(name):return hashlib.sha256((D/name).read_bytes()).hexdigest()
def trace(name):return {k:(v['calls'],v['sha256']) for k,v in read(name+'/source_trace.json').items()}
def check_pair(parent,candidate,traced=False):
    a=read(parent+'/receipt.json');b=read(candidate+'/receipt.json');assert stable(a)==stable(b),[k for k in stable(a).keys()|stable(b).keys() if stable(a).get(k)!=stable(b).get(k)]
    assert sha(parent+'/trades.csv')==sha(candidate+'/trades.csv')
    old,new=a['native_dispatch'],b['native_dispatch'];og,ng=old['groups'],new['groups']
    assert og.keys()==ng.keys();assert all(ng[k]==og[k]*(2 if traced and k.startswith('v7_') else 1) for k in og)
    assert old['stage']==new['stage'] and old['packet_checks']==new['packet_checks']
    # Every original V7 ridge, native tree head and distance evaluation remains;
    # the extra source-parity oracle runs it again only in instrumented trace.
    assert new['native']['heads']==old['native']['heads']+(2*sum(og[k] for k in og if k.startswith('v7_')) if traced else 0)
    assert new['native']['banks']==old['native']['banks']+(sum(og[k] for k in og if k.startswith('v7_')) if traced else 0)
    s10a,s10b=read(parent+'/speed10_stats.json'),read(candidate+'/speed10_stats.json')
    assert s10a['feature']==s10b['feature'] and s10a['factor']==s10b['factor']
    for k,v in s10a['dispatch'].items():assert s10b['dispatch'][k]==v*(2 if traced and k in ('ridge','euclidean') else 1),(k,v,s10b['dispatch'][k])
    assert read(parent+'/speed9_stats.json')==read(candidate+'/speed9_stats.json')
    packet=b['native_source_packets'];n=packet['native'];c=packet['calls'];rows=og['v5']
    assert n['r5a_calls']==n['r5b_calls']==n['v4_calls']==n['v7_calls']==rows;assert n['r5_calls']==2*rows and n['r5_heads']==16*rows
    assert c['r5_native']==2*rows and c['v4_native']==c['v7_native']==rows
    assert not any(k.endswith('_fallback') for k in c)
    for k,ct in [('r5',2*rows),('v4',rows),('v7',rows)]:assert c.get(k+'_parity',0)==(ct if traced else 0)
    r=dict(quotes=a['quotes'],parent_s=a['elapsed_s'],candidate_s=b['elapsed_s'],parent_qps=a['quotes']/a['elapsed_s'],candidate_qps=b['quotes']/b['elapsed_s'],gain_pct=100*(a['elapsed_s']/b['elapsed_s']-1),offers=b['offers'],entries=b['entries'],trade_sha256=sha(candidate+'/trades.csv'),exact_receipt=True,exact_trades=True,packet_counts=packet,diagnostic_dispatch_moved={k:new['native'][k]-v for k,v in old['native'].items()},rolling120=b['rolling120'],progress=read(candidate+'/progress.json'))
    if traced:
        aa,bb=trace('../native_packets/full_parity30k'),trace(candidate);assert aa==bb
        assert sha('../native_packets/full_parity30k/trades.csv')==r['trade_sha256']
        r.update(exact_source_trace=True,trace_calls=sum(x[0] for x in bb.values()),trace_categories=len(bb),speed_not_comparable=True)
    return r
r=dict(parent_commit='09bb843aaf8b5eae533bd121acb0f1055a90af24',scope='January chronological engineering only, fixed full inherited entry and lifecycle; no new fit, trading authority or full population claim',profile=read('profile_selected.json'),traced=check_pair('profile30k','parity30k',True),timed=[])
for a,b in [('parent60k','all60k'),('parent60k_repeat','all60k_repeat')]:
    if (D/a/'receipt.json').exists() and (D/b/'receipt.json').exists():r['timed'].append(check_pair(a,b))
if len(r['timed'])==2:
    runs=r['timed'];a=sum(x['parent_s'] for x in runs);b=sum(x['candidate_s'] for x in runs);q=sum(x['quotes'] for x in runs);r['paired']=dict(parent_qps=q/a,candidate_qps=q/b,gain_pct=100*(a/b-1),pair_gains=[x['gain_pct'] for x in runs]);r['preferred']='all' if min(r['paired']['pair_gains'])>0 else 'parent native_packets allocated; keep candidate for further measurement'
    elapsed=[0.,0.];count=0
    for parent,cand in [('parent60k','all60k'),('parent60k_repeat','all60k_repeat')]:
        for i,name in enumerate((parent,cand)):
            rows=[json.loads(line) for line in (D/(name+'.log')).read_text().splitlines() if line.startswith('{')]
            elapsed[i]+=rows[-1]['elapsed_s']-rows[0]['elapsed_s']
            if i==0:count+=rows[-1]['received']-rows[0]['received']
    r['post_initial_block']=dict(parent_qps=count/elapsed[0],candidate_qps=count/elapsed[1],gain_pct=100*(elapsed[0]/elapsed[1]-1),scope='same paired 60k runs after first 1025 received quotes; not all setup overhead removed')
else:r['preferred']='parent; paired qualification pending' 
if (D/'fixture.json').exists():r['fixture']=read('fixture.json')
(D/'qualification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:r[k] for k in ('preferred','paired') if k in r},indent=2));print('Traced packet counts',r['traced']['packet_counts'])
