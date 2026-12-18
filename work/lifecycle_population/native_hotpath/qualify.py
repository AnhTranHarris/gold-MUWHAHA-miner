"""Qualify the frozen candidates against the exact runtime (no training)."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
def read(path):return json.loads((D/path).read_text())
def stable(receipt):return {k:v for k,v in receipt.items() if k not in ('elapsed_s','native_hotpath')}
def trace(path):return {k:{j:v[j] for j in ('calls','sha256')} for k,v in read(path).items()}
def digest(path):return hashlib.sha256((D/path).read_bytes()).hexdigest()
def pair(parent,child,trace_enabled=False):
 p=read(parent+'/receipt.json');c=read(child+'/receipt.json')
 result={'quotes':p['quotes'],'parent_elapsed_s':p['elapsed_s'],'candidate_elapsed_s':c['elapsed_s'],
 'parent_quotes_per_second':p['quotes']/p['elapsed_s'],'candidate_quotes_per_second':c['quotes']/c['elapsed_s'],
 'speed_change_pct':100*(p['elapsed_s']/c['elapsed_s']-1),'exact_receipt_excluding_elapsed_and_new_counters':stable(p)==stable(c),
 'trades_sha256':digest(child+'/trades.csv'),'exact_trades':digest(parent+'/trades.csv')==digest(child+'/trades.csv'),
 'candidate_counters':c.get('native_hotpath',{}),'opportunities':c['offers'],'entries':c['entries'],
 'progress':read(child+'/progress.json'),'rolling120':c['rolling120'],'rolling120_learning':c['rolling120_learning'],
 'config':{k:c[k] for k in ('starting_capital','lot','positions','exit_policy','profit_weight','loss_entry_authority','fit_called','retrospective_direction')}}
 if trace_enabled:
  x=trace(parent+'/source_trace.json');y=trace(child+'/source_trace.json')
  result.update(exact_source_trace=x==y,source_trace_calls=sum(v['calls'] for v in y.values()),source_trace_categories=len(y))
 assert result['exact_receipt_excluding_elapsed_and_new_counters'] and result['exact_trades']
 if trace_enabled:assert result['exact_source_trace']
 return result
profile=read('profile_parent.json');libraries={v['library']:v['samples'] for v in profile['libraries']}
record={'parent_commit':'66e453a1956872c28f05e9d72baf4850cec20d17',
 'scope':'January engineering prefixes, all inherited runtime paths/configuration preserved; frozen fixtures are not other-month account replays; no new training; not an MT5 forward claim',
 'sampling_profile':{'samples':profile['samples'],'libraries':libraries,'python_numpy_percent':100*(libraries['python3.12']+libraries['_multiarray_umath.cpython-312-x86_64-linux-gnu.so'])/profile['samples'],
 'engine_percent':100*libraries['engine_policy_projection.so']/profile['samples']},
 'traced_30k':{s:pair('../coop_compute/qc30k',s,True) for s in ('qc_deadlines30k','qc_hotpath30k')},
 'untraced_100k':{s:pair('parent100k',s) for s in ('deadlines100k','hotpath100k') if (D/s/'receipt.json').exists()},
 'frozen_bundle_fixtures':read('fixtures.json'),'synthetic_deadlines_test':(D/'deadlines_test.log').read_text().splitlines(),
 'status':'both candidates exact-output engineering qualified, neither speed-qualified; preserve the accepted parent as default',
 'profile_diagnostic':'instrumented stage1: numpy.column_stack 225311 calls; LightGBM fast prediction 21763 calls; trace instrumentation costs are excluded from benchmark',
 'training_note':'No new training campaign or external model fit; prior causal runtime learning and fit_called flags retained.'}
(D/'qualification.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:{n:v[n] for n in ('candidate_quotes_per_second','parent_quotes_per_second','speed_change_pct','exact_trades')} for k,v in record['untraced_100k'].items()},indent=2))
