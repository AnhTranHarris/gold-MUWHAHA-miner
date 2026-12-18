from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
def read(path):return json.loads((D/path).read_text())
def sha(path):return hashlib.sha256((D/path).read_bytes()).hexdigest()
def match(parent,candidate,trace=False):
    p=read(parent+'/receipt.json');q=read(candidate+'/receipt.json')
    excluded=('elapsed_s','native_dispatch')
    stable=lambda r:{k:v for k,v in r.items() if k not in excluded}
    a=sha(parent+'/trades.csv');b=sha(candidate+'/trades.csv')
    assert stable(p)==stable(q) and a==b,(candidate,[k for k in p.keys()|q.keys() if p.get(k)!=q.get(k) and k not in excluded])
    v={'quotes':p['quotes'],'elapsed_parent_s':p['elapsed_s'],'elapsed_candidate_s':q['elapsed_s'],
       'parent_quotesPerSec':p['quotes']/p['elapsed_s'],'candidate_quotesPerSec':q['quotes']/q['elapsed_s'],
       'delta_pct':100*(p['elapsed_s']/q['elapsed_s']-1),'trades_exact':a==b,'receipt_exact':stable(p)==stable(q),
       'trade_sha256':a,'opportunities':q['offers'],'entries':q['entries'],'settled':read(candidate+'/progress.json')['closed_trades'],
       'balance_cents':read(candidate+'/progress.json')['balance_cents'],'max_drawdown_cents':read(candidate+'/progress.json')['max_equity_drawdown_cents'],
       'config':{k:q[k] for k in ('starting_capital','lot','positions','exit_policy','profit_weight','loss_entry_authority','fit_called','retrospective_direction')},
       'rolling120':q['rolling120'],'native_dispatch':q['native_dispatch']}
    def warm(run):
        log=D/(run+'.log')
        if not log.exists():return None
        rows=[json.loads(x) for x in log.read_text().splitlines() if x.startswith('{')]
        if len(rows)<2:return None
        a,b=rows[0],rows[-1]
        return (b['received']-a['received'])/(b['elapsed_s']-a['elapsed_s'])
    if not trace:
        wp,wq=warm(parent),warm(candidate)
        if wp and wq:v.update(parent_warm_quotesPerSec=wp,candidate_warm_quotesPerSec=wq,warm_delta_pct=100*(wq/wp-1))
    if trace:
        f=lambda k:{c:(v['calls'],v['sha256']) for c,v in read(k+'/source_trace.json').items()}
        x,y=f(parent),f(candidate);assert x==y
        v.update(exact_trace=True,trace_callbacks=sum(t[0] for t in y.values()),trace_categories=len(y))
    return v
res=dict(parent_commit='66e453a1956872c28f05e9d72baf4850cec20d17',scope='Chronological January prefix QC; no training campaign, no external new model fit, inherited causal runtime learning continues; not MT5 forward performance',
         synthetic_stack_fixture=read('stack_fixture.json'),traced={},
         uninstrumented={},status='candidate only until reproducible exact-output speed qualification')
for k in ('deep_fixture.json','bundle_fixture.json','bank_fixture.json'): 
    if (D/k).exists():res[k[:-5]]=read(k)
for s in ('parity30k','deep_parity30k'):
    if (D/s/'receipt.json').exists():res['traced'][s]=match('../coop_compute/qc30k',s,True)
for s in ('both100k','stack100k','deep100k','deep_stack100k'):
    if (D/s/'receipt.json').exists():res['uninstrumented'][s]=match('parent100k',s)
for s in ('both100k_repeat','deep100k_repeat','bank100k'):
    if (D/s/'receipt.json').exists() and (D/'parent100k_repeat/receipt.json').exists():
        res['uninstrumented'][s]=match('parent100k_repeat',s)
if all(k in res['uninstrumented'] for k in ('deep100k','deep100k_repeat')):
    pairs=[res['uninstrumented'][k] for k in ('deep100k','deep100k_repeat')]
    pp=sum(v['elapsed_parent_s'] for v in pairs);cc=sum(v['elapsed_candidate_s'] for v in pairs)
    res['deep_paired_summary']={'pairs':2,'parent_qps':200000/pp,'candidate_qps':200000/cc,'gain_pct':100*(pp/cc-1),
        'pair_gains_pct':[v['delta_pct'] for v in pairs],
        'note':'two paired prefixes, not proof of a large speedup or full-population throughput'}
    res['status']='exact-output engineering candidates; deep is preferred optional January engineering runner, accepted parent remains canonical pending wider qualification' if all(v['delta_pct']>0 for v in pairs) else 'exact-output engineering candidates; retain accepted parent until reproducible gain'
    res['selected_engineering_stage']='deep' if all(v['delta_pct']>0 for v in pairs) else None
(D/'qualification.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps({s:{k:v[k] for k in ('candidate_quotesPerSec','parent_quotesPerSec','delta_pct','receipts_exact' if 'receipts_exact' in v else 'receipt_exact')} for s,v in res['uninstrumented'].items()},indent=2))
