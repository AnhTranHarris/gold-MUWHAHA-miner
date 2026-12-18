from pathlib import Path
import hashlib,json,re,pstats
D=Path(__file__).resolve().parent
def read(p):return json.loads((D/p).read_text())
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def stable(r):return {k:v for k,v in r.items() if k not in ('elapsed_s','native_dispatch','native_v5v7')}
def trace(n):return {k:(v['calls'],v['sha256']) for k,v in read(n+'/source_trace.json').items()}
def check_pair(a,b,parity=False):
    pa,pb=read(a+'/receipt.json'),read(b+'/receipt.json')
    assert stable(pa)==stable(pb),[k for k in stable(pa).keys()|stable(pb).keys() if stable(pa).get(k)!=stable(pb).get(k)]
    assert sha(a+'/trades.csv')==sha(b+'/trades.csv')
    # Preserve all original resident frozen model dispatches, features and
    # authority model calls. Only V7's redundant center preparation moves.
    x,y=pa['native_dispatch'],pb['native_dispatch']
    for k in ('groups','stage','packet_checks'):assert x[k]==y[k],k
    for k in (('heads','banks') if parity else ('heads','banks','multirow','strided')):assert x['native'][k]==y['native'][k],k
    u,v=read(a+'/speed10_stats.json'),read(b+'/speed10_stats.json')
    for k in ('feature','factor'):assert u[k]==v[k]
    for k,val in u['dispatch'].items():
        assert v['dispatch'].get(k,0)==(val*(2 if parity else 0) if k=='euclidean' else val),(k,val,v['dispatch'].get(k,0))
    assert read(a+'/speed9_stats.json')==read(b+'/speed9_stats.json')
    new=pb['native_v5v7'];n=new['native'];c=new['calls'];rows=x['groups']['v5']
    assert c['v5_shared_calls']==n['v5_pack']==c['v7_distance_calls']==rows
    assert c.get('v5_pack_parity',0)==c.get('v7_parity',0)==(rows if parity else 0)
    assert not c.get('v5_pack_fallback') and not c.get('v7_fallback')
    ans=dict(quotes=pa['quotes'],offers=pb['offers'],entries=pb['entries'],closed=read(b+'/progress.json')['closed_trades'],exact_receipt=True,exact_trades=True,trade_sha256=sha(b+'/trades.csv'),window=pb['speed_window'],packets=new,model_heads=y['native']['heads'],counters_delta={k:y['native'][k]-x['native'][k] for k in x['native']})
    if parity:
        aa,bb=trace(a),trace(b);assert aa==bb;ans.update(exact_trace=True,trace_calls=sum(t[0] for t in aa.values()),trace_categories=len(aa))
    else:
        ta,tb=read(a+'/timing.json'),read(b+'/timing.json');assert ta['quotes']==tb['quotes']==28975
        end=lambda k:float(re.search(r'WallSeconds=([0-9.]+)',(D/(k+'.log')).read_text())[1])
        ans.update(parent=ta,candidate=tb,parent_total_s=pa['elapsed_s'],candidate_total_s=pb['elapsed_s'],parent_launch_wall_s=end(a),candidate_launch_wall_s=end(b),
                   wall_gain_pct=100*(ta['wall_s']/tb['wall_s']-1),cpu_gain_pct=100*(ta['cpu_s']/tb['cpu_s']-1))
    return ans

p=pstats.Stats(str(D/'profile_random30k/python_profile.pstats'));wanted=[]
for (file,line,name),(cc,nc,tt,ct,_) in p.stats.items():
    if any(q in file for q in ('dispatch_exact.py','v5_last.py','v5_prefix.py','original_v7/broad.py','r132_native_connection.py','speed10/dispatch_frozen.py','native_source_packets/fast.py','feature_exact.py')) and ct>=.05:
        wanted.append(dict(file=file.split('/')[-1],name=name,calls=nc,self_s=tt,cumulative_s=ct))
wanted.sort(key=lambda r:-r['cumulative_s'])
(D/'profile_selected.json').write_text(json.dumps(wanted,indent=2)+'\n')
r=dict(parent_runtime_commit='a1a7db497b60470f524e01d0d3460725e53c71c7',scope='Random 30k chronological January speed engineering, not full-population prediction or profitability validation',profile=wanted,fixtures=read('fixture.json'),traced=check_pair('reference_trace30k','parity_random30k',True))
if (D/'fixture_v5_prefix.json').exists():r['v5_prefix_fixture']=read('fixture_v5_prefix.json')
runs=[check_pair(a,b) for a,b in [('parentA','candidateB'),('parentA2','candidateB2')]]
r['timed']=runs
n=sum(x['parent']['quotes'] for x in runs);pt=sum(x['parent_total_s'] for x in runs);ct=sum(x['candidate_total_s'] for x in runs)
q={}
for k in ('wall_s','cpu_s'):
    a=sum(x['parent'][k] for x in runs);b=sum(x['candidate'][k] for x in runs)
    q[k]=dict(parent_qps=n/a,candidate_qps=n/b,gain_pct=100*(a/b-1),parent_s=a,candidate_s=b)
q['engine_total']=dict(parent_qps=60000/pt,candidate_qps=60000/ct,gain_pct=100*(pt/ct-1))
pa=sum(x['parent_launch_wall_s'] for x in runs);ca=sum(x['candidate_launch_wall_s'] for x in runs)
q['launch_total']=dict(parent_qps=60000/pa,candidate_qps=60000/ca,gain_pct=100*(pa/ca-1))
q['cpu_wall_ratio']=dict(parent=q['cpu_s']['parent_s']/q['wall_s']['parent_s'],candidate=q['cpu_s']['candidate_s']/q['wall_s']['candidate_s'])
r['pooled']=q
# Measure both individual pairs, not only the best or a single aggregate.
r['preferred']='candidate' if 'v5_prefix_fixture' in r and all(x['wall_gain_pct']>0 and x['cpu_gain_pct']>0 for x in runs) and q['engine_total']['gain_pct']>0 else 'parent; candidate not promoted'
if (D/'approved_prefix30k/receipt.json').exists():
    a0,b0='../native_source_packets/parity30k','approved_prefix30k'
    aa,bb=trace(a0),trace(b0);assert aa==bb
    assert sha(a0+'/trades.csv')==sha(b0+'/trades.csv')
    a1,b1=read(a0+'/receipt.json'),read(b0+'/receipt.json')
    stable_prefix=lambda d:{k:v for k,v in d.items() if k not in ('elapsed_s','native_dispatch','native_v5v7','native_source_packets')}
    assert stable_prefix(a1)==stable_prefix(b1)
    r['approved_prefix_check']=dict(quotes=b1['quotes'],trace_calls=sum(v[0] for v in aa.values()),exact_trace=True,exact_trades=True,entries=b1['entries'],offers=b1['offers'],closed=read(b0+'/progress.json')['closed_trades'],trade_sha256=sha(b0+'/trades.csv'),packets=b1['native_v5v7'])
else:r['preferred']='parent; approved launcher prefix check pending'
(D/'qualification.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(dict(preferred=r['preferred'],pooled=q,pairs=[(x['wall_gain_pct'],x['cpu_gain_pct']) for x in runs],trace_calls=r['traced']['trace_calls']),indent=2))
