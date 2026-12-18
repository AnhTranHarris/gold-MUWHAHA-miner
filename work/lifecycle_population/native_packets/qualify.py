"""Only accept exact decisions, source traces, causal receipts and accounted moved diagnostics."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def read(p):return json.loads((D/p).read_text())
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def trace(p):return {k:(v['calls'],v['sha256']) for k,v in read(p+'/source_trace.json').items()}
def warm(k):
    path=D/(k+'.log')
    if not path.is_file():return None
    rows=[json.loads(x) for x in path.read_text().splitlines() if x.startswith('{')]
    if len(rows)<2:return None
    a,b=rows[0],rows[-1]
    return (b['received']-a['received'])/(b['elapsed_s']-a['elapsed_s'])
def stable(r):return {k:v for k,v in r.items() if k not in ('elapsed_s','native_packets','native_dispatch','coop_compute')}
def compare(p,q,traced=False):
    a,b=read(p+'/receipt.json'),read(q+'/receipt.json')
    assert stable(a)==stable(b),(q,[k for k in stable(a).keys()|stable(b).keys() if stable(a).get(k)!=stable(b).get(k)])
    x,y=sha(p+'/trades.csv'),sha(q+'/trades.csv');assert x==y,q
    def c(r):return {k:v for k,v in r['coop_compute'].items() if k not in ('v20_cold_main','v20_cold_passage')}
    assert c(a)==c(b),(c(a),c(b))
    pre,post=read(p+'/speed9_stats.json'),read(q+'/speed9_stats.json')
    assert pre['geometry']==post['geometry']
    for k in pre['stage']:
        if k not in ('v19_native','v20_native'):assert pre['stage'][k]==post['stage'][k]
    own=b['native_packets'];counts=own['native'];calls=own['calls']
    assert counts['v19_packets']+calls.get('v19/fallback',0)==pre['stage']['v19_native']
    assert counts['v20_packets']+calls.get('v20/fallback',0)==pre['stage']['v20_native']
    # Prior route/coop counters are implementation counters. New native packet
    # calls replace them; parity replays the old graph on a disjoint state.
    for v in ('v19','v20'):
        old=pre['stage'][v+'_native'];now=post['stage'].get(v+'_native',0);n=counts[v+'_packets'];f=calls.get(v+'/fallback',0);verify=calls.get(v+'/parity',0)
        assert now==f+verify,(q,v,old,now,n,f,verify)
    for k in ('v20_cold_main','v20_cold_passage'):
        assert a['coop_compute'][k]==counts['v20_packets']+calls.get('v20/fallback',0)
        assert b['coop_compute'].get(k,0)==calls.get('v20/fallback',0)+calls.get('v20/parity',0)
    group=lambda r:{k:v for k,v in r['native_dispatch']['groups'].items() if not k.endswith('/parity')}
    assert group(a)==group(b)
    s10a,s10b=read(p+'/speed10_stats.json'),read(q+'/speed10_stats.json')
    if traced:
        assert s10a['feature']==s10b['feature'] and s10a['factor']==s10b['factor']
        for k,v in s10a['dispatch'].items():
            assert v==s10b['dispatch'][k]*(2 if k in ('ridge','euclidean') else 1),(k,v,s10b['dispatch'][k])
    else:assert s10a==s10b
    if own.get('transport')=='direct':
        assert counts['v19_direct']==counts['v19_packets'] and counts['v20_direct']==counts['v20_packets']
        assert calls['direct_transport']==counts['v19_packets']+counts['v20_packets']
        assert calls['v20/direct_bound_owner']==1
    assert counts['v19_warm_packets']==counts['v20_warm_packets']==0 # January only, inherited fold availability
    r={'quotes':a['quotes'],'parent_s':a['elapsed_s'],'candidate_s':b['elapsed_s'],
       'parent_qps':a['quotes']/a['elapsed_s'],'candidate_qps':b['quotes']/b['elapsed_s'],
       'gain_pct':100*(a['elapsed_s']/b['elapsed_s']-1),'exact_trades':True,'trade_sha256':x,
       'exact_stable_receipt':True,'moved_diagnostics_reconciled':True,'native_packets':own,
       'reference_prior_routes':pre,'candidate_prior_routes':post,
       'candidate_coop_compute':b['coop_compute'],'config':{k:b[k] for k in ('starting_capital','lot','positions','exit_policy','profit_weight','loss_entry_authority','fit_called','retrospective_direction')},
       'rolling120':b['rolling120'],'offers':b['offers'],'entries':b['entries'],'progress':read(q+'/progress.json')}
    if traced:
        t1,t2=trace(p),trace(q);assert t1==t2
        r.update(exact_trace=True,trace_calls=sum(v[0] for v in t2.values()),trace_categories=len(t2))
    else:
        wp,wq=warm(p),warm(q)
        r.update(parent_warm_qps=wp,candidate_warm_qps=wq,warm_gain_pct=100*(wq/wp-1) if wp and wq else None)
    return r
r={'parent_checkpoint_commit':'54ee0fb42c2fd65e8ed6b26c1020dbddec68d439',
   'scope':'January engineering prefixes only; nine original frozen-bundle fixtures on captured features; no external fit, no changed authority or full market-population/MT5 forward claim',
   'whole_packet_fixtures':read('bundle_fixture.json'),'direct_packet_fixtures':read('direct_bundle_fixture.json'),
   'traced':{},'timed':{},'status':'engineering candidate only'}
for optional in ('warm_packet_bench','warm_allocated_packet_bench','edge_fixture'):
    if (D/(optional+'.json')).exists():r[optional]=read(optional+'.json')
for s in ('full_parity30k','direct_parity30k_v2'):
    if (D/s/'receipt.json').exists():r['traced'][s]=compare('../native_dispatch/deep_parity30k',s,True)
for p,q in [('parent100k','native100k'),('parent100k','direct100k'),('parent100k_repeat','direct100k_repeat'),('parent100k_repeat','native100k_repeat')]:
    if (D/p/'receipt.json').exists() and (D/q/'receipt.json').exists():r['timed'][q]=compare(p,q)
for key in ('direct','native'):
    names=(key+'100k',key+'100k_repeat')
    if all(x in r['timed'] for x in names):
        rr=[r['timed'][x] for x in names];a=sum(x['parent_s'] for x in rr);b=sum(x['candidate_s'] for x in rr)
        r[key+'_paired']={'pairs':2,'parent_qps':200000/a,'candidate_qps':200000/b,'gain_pct':100*(a/b-1),'pair_gains':[x['gain_pct'] for x in rr]}
eligible={key:r[key+'_paired'] for key in ('native','direct') if key+'_paired' in r and min(r[key+'_paired']['pair_gains'])>0}
if eligible:
    preferred=max(eligible,key=lambda key:eligible[key]['candidate_qps'])
    r['preferred_engineering_candidate']='allocated' if preferred=='native' else preferred
    r['status']='paired speed improvement and exact engineering replay; not production or full-population qualified'
else:
    r['preferred_engineering_candidate']='parent deep; retain both packet candidates'
    r['status']='exact engineering candidate only; no repeated positive end-to-end speed result yet'
(D/'qualification.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({k:{v:x[v] for v in ('parent_qps','candidate_qps','gain_pct','exact_trades','exact_stable_receipt')} for k,x in r['timed'].items()},indent=2))
