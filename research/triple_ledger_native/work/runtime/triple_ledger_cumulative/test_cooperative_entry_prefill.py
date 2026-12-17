"""Native pre-fill transport regression using real frozen dual/loss banks.
The independently trained triple cooperative model does not exist yet. A
synthetic candidate is confined to the transport test, never model inference.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
from types import SimpleNamespace,MappingProxyType
import json,numpy as np
import test_joint_entry_native as T
from inherited_dual_entry.cooperative_entry import CooperativeEntry,VARIANTS,UNAVAILABLE
from inherited_dual_entry.triple_handoff import LossHandoff,digest
from inherited_dual_entry.source import NativeHandoff
from inherited_dual_entry.route_handoff import RouteHandoff
from r99_operational_port import OperationalR99Port
from r99_book_connection import ORIGINS,SIDES
W=T.W;out=W.parent/'tl_run_results/inherited_dual_entry';raw=W.parent/'tl_range05_scratch/raw';receipts=[]
for month in (8,9):
    q=np.memmap(raw/f'month{month:02}.bin',T.QT,'r');dp=out/f'm{month:02}_dual_entry.npz';lp=out/f'm{month:02}_loss_entry.npz'
    with np.load(dp) as z:f=z['f'];chosen=z['decision'];score=z['score']
    D=NativeHandoff(dp,f,mode=16);L=LossHandoff(lp,f,q,mode=16,quote_sha256=digest(raw/f'month{month:02}.bin'),profit_bank=dp)
    R=RouteHandoff(f,q,out/f'm{month:02}_route_entry.npz',quote_sha256=L.manifest['quote_sha256'],loss_manifest=L.manifest)
    start=0;end=20000;ix=np.flatnonzero((f>start)&(f<end-1));assert len(ix)>10
    T.q=np.array(q[start:end]);T.n=len(T.q);T.f0=np.ascontiguousarray(f[ix]-start,'i4');T.s0=np.ascontiguousarray(chosen[ix],'i1');T.f=np.repeat(T.f0,2);T.N=len(ix);T.s=np.tile(np.array([0,1],'i1'),T.N);T.off=np.zeros(len(T.f)+1,'i4');T.scores=np.ascontiguousarray(score[ix].reshape(-1,14),'f4');T.th=np.zeros(2,'f8')
    T.profit,T.state,T.group,T.legacy=tuple(np.ascontiguousarray(x[ix]) for x in D.arrays);T.loss,ls,lg,ll,T.valid,T.fit=tuple(np.ascontiguousarray(x[ix]) for x in L.arrays);np.testing.assert_array_equal(T.state,ls);np.testing.assert_array_equal(T.group,lg);T.available=(T.valid==1)&(T.fit<T.q['t'][T.f0-1]);assert T.available.all();R.frames=np.ascontiguousarray(R.frames[ix]);R.frames['fill']=T.f0
    base,_,_=T.run('engine_aovl_triple_joint_native.so',16,True,True,R)
    C=CooperativeEntry(T.N)
    # Real prefill method and native callback; only the not-yet-trained
    # forward decision publication is synthetic. No forecast fit or strategy.
    p=OperationalR99Port.__new__(OperationalR99Port);p.provider=None;C.attach(p)
    def consumer(port,h,k,d,t,state,parent,dual):
        p.last=(d,{});p.source=SimpleNamespace(rows=[{'d':d,'dt':t}]);p.last_publications=None;p.last_candidate=None
        if k%3==0:
            p.provider=object();p.last_publications={(1,6):dict(mode=1,state=6,decision_ms=t,decision_index=0,origin_forecasts={o:None for o in ORIGINS},six_cooperative_values={s:None for s in SIDES},trained_before_ms=t-1)};p.last_candidate={(1,'R99_unified'):1-dual if dual>=0 else 0}
        elif k%3==1:
            p.provider=object();p.last_candidate={(1,'R99_unified'):-1}
        return C(port,h,k,d,t,state,parent,dual)
    cand,_,extra=T.run('engine_aovl_triple_joint_native.so',16,True,True,R,consumer,advanced=True)
    for a,b in zip(base,cand):np.testing.assert_array_equal(a,b)
    assert C.counts['callbacks']==T.N and C.counts['current_source']==T.N and C.counts['original_unified_candidate']>0
    assert C.counts['admission_difference_observed']>0
    assert np.any(C.decisions==UNAVAILABLE) and np.any(C.decisions==-1) and np.any(C.decisions>=0)
    assert p.prefill_publication(-100,-100) is None
    # Current native port rejects an incomplete six-receiver publication.
    p.last=(1,{});p.source=SimpleNamespace(rows=[{'d':1,'dt':2}]);p.last_candidate={};p.last_publications={(1,6):dict(mode=1,state=6,decision_ms=2,decision_index=0,origin_forecasts={o:None for o in ORIGINS},six_cooperative_values={},trained_before_ms=1)}
    try:p.prefill_publication(1,2)
    except ValueError:pass
    else:raise AssertionError('incomplete receiver set accepted')
    receipts.append(dict(month=month,quotes=T.n,offers=T.N,loss_eligible=int(T.available.sum()),transport=C.receipt(),native_route=extra['route'],protected_execution_exact=True))
    print(receipts[-1],flush=True)
r=dict(scope='real August and September frozen native banks; synthetic cooperative decision transport only',months=receipts,new_fit=False,policy_promoted=False,stale_and_incomplete_source_rejected=True)
(W/'cooperative_entry_prefill_receipt.json').write_text(json.dumps(r,indent=2)+'\n')
