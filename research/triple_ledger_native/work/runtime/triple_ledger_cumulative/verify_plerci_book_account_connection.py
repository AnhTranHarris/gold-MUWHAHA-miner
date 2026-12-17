"""Focused native branch connection evidence on original April quote/forecast tape."""
import json, sys, hashlib
from pathlib import Path
import numpy as np
from verify_plerci_native_veto import NativeMaturityBranches
from plerci_native_branch_teacher import qload
from plerci_opportunity_teacher_connection import native_book_records
from plerci_book_account_connection import BookAccountCohorts,original_arguments
from r99_r61_ordinary_consumers import LANES
W=Path(__file__).resolve().parent
O=W.parent/'tl_run_results/connection_dec13_account';O.mkdir(exist_ok=True)
q=qload(4)[:100000]
z=dict(np.load(W/'plerci_veto_hft_m4_100000.npz'));e=dict(np.load(W/'plerci_veto_protection_m4_100000.npz'))
a=NativeMaturityBranches(4,q,z,e);journal=[]
a.book_journal_sink=lambda q,f,s,out,dual,loss:journal.append((q,f,s,out,dual,loss))
hi=int(np.searchsorted(a.times,q['t'][-1]-33000,'left'));a.run(0,hi,0,100.)
qq,f,s,out,dual,loss=journal.pop();records=native_book_records(qq,f,s,out,dual,loss)
print('native journal',len(f),int((out[:,0]==1).sum()),len(records),len(qq),flush=True)
from plerci_book_account_connection import paired_sources
zz,ee=paired_sources(z,e,np.arange(hi),0);zz['chosen']=z['chosen'][:hi].copy()
cohorts=BookAccountCohorts(4,qq,zz,ee,out,records)
from plerci_book_account_connection import reload_inputs
source=W.parent/'tl_range05_scratch/raw/month04.bin';history=O/'month04_99856_diagnostic.npz'
cohorts.publish(history,source,complete=False)
restored=reload_inputs(history,source,diagnostic_sources=(zz,ee))
assert restored.cohorts.keys()==cohorts.cohorts.keys() and restored.records==cohorts.records
cohorts=restored

summary=[];bindings={};cut=int(qload(5)['t'][0]);n=int(sys.argv[1]) if len(sys.argv)>1 else 1
for b,d in sorted(cohorts.cohorts):
    c=cohorts.cohorts[b,d];print('cohort',b,d,c['known'],c['universe'],flush=True)
    result=cohorts.produce(b,d,window_limit=n)
    if result is None:continue
    for typ in ('episode','action','natural','stress'):
        result[typ].to_csv(O/f'book{b}_side{d}_{typ}.csv',index=False)
    plan=cohorts.plan(b,d)['binder'](result,cut,O/'deferred');bindings[b,d]=plan
    row=dict(book=b,side=d,cohort_known=c['known'],cohort_universe=c['universe'],episode=len(result['episode']),action=len(result['action']),natural=len(result['natural']),stress=len(result['stress']),account_scenario_runs=len(result['runs']),reserve_bindings=len(plan['reserve']),episode_bindings=sum(len(v) for v in plan['episode'].values()),action_bindings=sum(len(v) for v in plan['action'].values()),release_bindings=sum(len(v) for v in plan['release'].values()),quote_rows=result['quote_rows'],quote_hash=result['quote_hash'],branch_counts=result['branch_counts'])
    summary.append(row);print(row,flush=True)
    (O/'book_account_receipt.json').write_text(json.dumps(dict(rows=summary,fit_called=False,authority_changed=False,scope='bounded native book-conditioned account branches; not independently learned policies'),indent=2)+'\n')
lanes={str(k):bindings.get((k[0],k[1]) if k[2]==-1 else (k[2],k[3])) for k in LANES}
receipt=dict(rows=summary,lanes=len(lanes),populated_lanes=sum(v is not None and any(v[k] for k in ('episode','action','release','reserve')) for v in lanes.values()),native_quote_rows=len(qq),native_book_records=len(records),native_admitted=int((out[:,0]==1).sum()),diagnostic_inputs_roundtrip=True,fit_called=False,authority_changed=False,full_month=False,scope='bounded native book-conditioned account branches; not independently learned policies')
(O/'book_account_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt,flush=True)
