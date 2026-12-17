"""Replay saved genuine R05/R08 diagnostic readers against exact raw prefixes.
No native history is promoted to a complete month and no fitting is invoked.
Usage: python verify_protection_prior_handoffs.py JAN_TAPE MARCH_TAPE OUT
The tapes must include at least one following quote beyond each witness.
"""
import sys,json,hashlib,inspect
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime,timezone
import numpy as np
from protection_prior_handoffs import LANES,R08_VARIANTS,R05PriorHistory,R08PriorHistory
W=Path(__file__).resolve().parent
R=W.parent/'tl_run_results'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check_reject(f):
    try:f()
    except (ValueError,FileNotFoundError):return True
    raise AssertionError('ineligible diagnostic accepted')
def ref(month,path,tape):
    return SimpleNamespace(month=month,path=path,tape=tape,sha256=sha(path))
def run(jan,march,out):
    p05=R/'r05_integration/focused_native.npz';p08=R/'r08_financial_integration/focused_native.npz'
    j=ref(1,p05,jan);m=ref(3,p08,march)
    cut2=int(datetime(2026,2,1,tzinfo=timezone.utc).timestamp()*1000);cut4=int(datetime(2026,4,1,tzinfo=timezone.utc).timestamp()*1000)
    a=R05PriorHistory.reopen(j,cut2,diagnostic=True);b=R08PriorHistory.reopen(m,cut4,diagnostic=True)
    rejected=[check_reject(lambda:R05PriorHistory.reopen(j,cut2)),check_reject(lambda:R08PriorHistory.reopen(m,cut4))]
    # Real publisher attachment uses current history, but absent complete prior
    # remains unavailable. No synthetic complete month or promoted receipt.
    r5=R05PriorHistory(out,jan.parent,1,int(a.q['t'][0]));proof5=r5.attach(a)
    r8=R08PriorHistory(out,march.parent,3,cut4);proof8=r8.attach(b)
    rejected += [check_reject(lambda:a.prior_recipient_lanes[LANES[0]]['fit_arguments']()),check_reject(lambda:R08PriorHistory.plan_history(b,4,LANES[0],0))]
    jobs=0;known5=0;lanes5=0
    for key in LANES:
        p=R05PriorHistory.plan_history(a,key,2,out,diagnostic=True)
        assert p['recipient']==key[:2] and p['teacher']==key[2:] and not p['fit_called']
        jobs+=len(p['source_jobs']);known5+=p['known'];lanes5+=p['known']>0
        for name,fn,args in p['source_jobs']:assert callable(fn) and isinstance(args,inspect.BoundArguments)
    count8=0;known8={};pop8={}
    for key in LANES:
        for v,role in R08_VARIANTS:
            p=R08PriorHistory.plan_history(b,4,key,v,role,diagnostic=True)
            assert p['recipient']==key[:2] and p['teacher']==key[2:] and not p['fit_called'] and not p['training_eligible']
            count8+=1;name=str(v);known8[name]=known8.get(name,0)+int(p['known']);pop8[name]=pop8.get(name,0)+int(p['known']>0)
    assert jobs==150 and count8==750 and all(rejected)
    return dict(r05=dict(quotes=int(a.data['quote_rows']),rows=len(a.data['x']),source_jobs=jobs,populated_lanes=lanes5,known_recipient_rows=int(known5),attachment=proof5,history_sha256=j.sha256,quote_sha256=str(a.data['quote_hash'])),r08=dict(quotes=int(b.data['quote_rows']),landmarks=len(b.data['book']),variant_role_plans=count8,known_recipient_rows=known8,populated_variant_role_lanes=pop8,attachment=proof8,history_sha256=m.sha256,quote_sha256=str(b.data['quote_hash'])),diagnostic_exclusion_checks=rejected,full_native_month=False,fit_called=False,authority_changed=False)
if __name__=='__main__':
    a,b,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True);proof=run(a,b,out);(out/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
