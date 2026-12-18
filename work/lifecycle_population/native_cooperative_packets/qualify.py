"""Compare full inherited runtime exact outputs and paired chronological timings."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def read(n):return json.loads((D/n).read_text())
def sha(n):return hashlib.sha256((D/n).read_bytes()).hexdigest()
def stable(r):return {k:v for k,v in r.items() if k not in ('elapsed_s','native_dispatch','native_cooperative_packets')}
def trace(n):return {k:(v['calls'],v['sha256']) for k,v in read(n+'/source_trace.json').items()}
def progress(n):return {k:v for k,v in read(n+'/progress.json').items() if k!='elapsed_s'}
def check_pair(a,b,traced=False):
    x,y=read(a+'/receipt.json'),read(b+'/receipt.json')
    assert stable(x)==stable(y),[k for k in stable(x).keys()|stable(y).keys() if stable(x).get(k)!=stable(y).get(k)]
    assert sha(a+'/trades.csv')==sha(b+'/trades.csv')
    assert progress(a)==progress(b), (a,b)
    da,db=x['native_dispatch'],y['native_dispatch']
    for k in ('groups','stage','packet_checks'):assert da[k]==db[k],k
    for k in ('heads','banks','multirow','strided'):assert da['native'][k]==db['native'][k],k
    sa,sb=read(a+'/speed10_stats.json'),read(b+'/speed10_stats.json')
    for k in ('feature','factor'):assert sa[k]==sb[k],k
    rows=da['groups']['v5'];v18=sa['feature']['v18_native']
    for k,v in sa['dispatch'].items():assert sb['dispatch'][k]==v+(rows if traced and k in ('logistic','kmeans') else 0),(k,v,sb['dispatch'][k])
    assert read(a+'/speed9_stats.json')==read(b+'/speed9_stats.json')
    pn=y['native_cooperative_packets'];n=pn['native'];c=pn['calls']
    assert n['cde_calls']==n['v6_calls']==rows and n['cde_heads']==rows*16 and n['v6_heads']==rows*6
    assert n['v18_calls']==n['v18_probe_steps']==v18 and n['v18_warm']==n['v18_route_steps']==0
    for k,v in [('cde',rows),('v6',rows),('v18',v18)]:
        assert c[k+'_native']==v and c.get(k+'_parity',0)==(v if traced else 0)
    assert not any(k.endswith('_fallback') for k in c)
    res=dict(quotes=x['quotes'],parent_s=x['elapsed_s'],candidate_s=y['elapsed_s'],parent_qps=x['quotes']/x['elapsed_s'],candidate_qps=y['quotes']/y['elapsed_s'],gain_pct=100*(x['elapsed_s']/y['elapsed_s']-1),offers=y['offers'],entries=y['entries'],trade_sha256=sha(b+'/trades.csv'),exact_receipt=True,exact_trades=True,packets=pn,diagnostic_dispatch_delta={k:db['native'][k]-v for k,v in da['native'].items()},rolling120=y['rolling120'],progress=read(b+'/progress.json'))
    if traced:
        aa,bb=trace('../native_source_packets/parity30k'),trace(b);assert aa==bb
        assert sha('../native_source_packets/parity30k/trades.csv')==res['trade_sha256']
        res.update(exact_source_trace=True,trace_calls=sum(x[0] for x in bb.values()),trace_categories=len(bb),speed_not_comparable=True)
    return res
r=dict(parent_commit='a1a7db497b60470f524e01d0d3460725e53c71c7',scope='January exact chronological engineering only. Nine-month frozen V18 model fixtures are not nine-month market replay. No models fitted or deployed.',profile=read('profile_selected.json'),traced=check_pair('profile30k','parity30k',True),fixture=read('fixture.json'),timed=[])
for a,b in [('parent60k','all60k'),('parent60k_repeat','all60k_repeat')]:
    if (D/a/'receipt.json').exists() and (D/b/'receipt.json').exists():r['timed'].append(check_pair(a,b))
if len(r['timed'])==2:
    a=sum(p['parent_s'] for p in r['timed']);b=sum(p['candidate_s'] for p in r['timed']);q=sum(p['quotes'] for p in r['timed'])
    r['paired']=dict(parent_qps=q/a,candidate_qps=q/b,gain_pct=100*(a/b-1),pair_gains=[p['gain_pct'] for p in r['timed']])
    r['preferred']='all' if min(r['paired']['pair_gains'])>0 else 'parent; experimental candidate not promoted'
    elapsed=[0.,0.];q=0
    for parent,cand in [('parent60k','all60k'),('parent60k_repeat','all60k_repeat')]:
        for i,n in enumerate((parent,cand)):
            rows=[json.loads(line) for line in (D/(n+'.log')).read_text().splitlines() if line.startswith('{')]
            elapsed[i]+=rows[-1]['elapsed_s']-rows[0]['elapsed_s']
            if i==0:q+=rows[-1]['received']-rows[0]['received']
    r['post_initial_block']=dict(parent_qps=q/elapsed[0],candidate_qps=q/elapsed[1],gain_pct=100*(elapsed[0]/elapsed[1]-1))
else:r['preferred']='parent; paired qualification pending'
if (D/'isolated_benchmark.json').exists():r['isolated_benchmark']=read('isolated_benchmark.json')
(D/'qualification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:r[k] for k in ('preferred','paired','post_initial_block') if k in r},indent=2));print('Traced packets',r['traced']['packets'])
