"""Focused role-learner and scanner transport witness, not a cumulative replay."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np, tempfile, json, hashlib
from pathlib import Path
from types import SimpleNamespace
from ln26_29_connection import W,CLOCK,func,run,model,D
from ln30_composite_learning import prepare_reference_role_fold,NEAR,ASSIGN,DAY
from ln27_28_competing_learning import source_reference
q=np.memmap(W.parent/'tl_range05_scratch/raw/month02.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:250001]
archive=W.parent/'TL_V16_MASK_REPAIR_WORK/archives/R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip'
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);q.tofile(root/'quotes.bin')
    # A single original continuous invocation, exceeding the former guard.
    clock=run('ln27_clock_reference',[root/'quotes.bin'],CLOCK)
    assert isinstance(clock,np.memmap) and len(clock)>0 and np.all(np.diff(clock['t'])>0) and np.all(clock['t']<clock['fill']) and clock['fill'][-1]>q['t'][249999]-2000
    # The original half-second training clock, not the 1s policy clock.
    qt=q['t'];ids=np.r_[0,np.flatnonzero(qt[1:]//500!=qt[:-1]//500)+1];t=qt[ids];j=np.searchsorted(qt,t,'right');ok=j<len(q);ids=ids[ok];t=t[ok];f=qt[j[ok]];ids.astype('u4').tofile(root/'ids.bin')
    x=run('ln30_original_fast_struct',[root/'quotes.bin',root/'ids.bin'],np.dtype('f4')).reshape(-1,256)
    extra=func('LN30','role.py','extra',dict(DAY=DAY));feat=func('LN30','structural.py','feat',dict(extra=extra,F=155));features=feat(x,t)
    receiver=SimpleNamespace(month=2,train_t=t,train_f=f,train_role=features[:,:177],train_struct=features)
    cut=int(qt[-1]);jobs=prepare_reference_role_fold(receiver,archive,2,rng=np.random.default_rng(3001),cutoff_ms=cut)
    a,leg,pin=source_reference(archive,2);k,d=NEAR(f,a);hit=d<=1000;u=ASSIGN(f,a);pr=np.where(u>=0,1.,np.where(hit,.22,np.where(d<=4000,.14,.009)));cal=func('LN30','research.py','cal',dict(DAY=DAY))(t,f);ii=np.flatnonzero((~cal)&(t%DAY>=5000)&(f%DAY<DAY-5000)&(np.random.default_rng(3001).random(len(t))<pr)&(np.maximum(f+1000,np.where(hit,a[k,3],-1))<cut));expected=np.where(hit[ii],np.where(leg[k[ii]]==1,0,2)+np.where(a[k[ii],4]>0,1,2),0).astype('i1');mass=np.where(hit[ii],1/np.maximum(np.bincount(k[hit],minlength=len(a))[k[ii]],1),0).astype('f4');weights=(1/pr[ii]).astype('f4')*np.where(hit[ii],mass,1)
    for n,v in jobs.items():
        assert np.array_equal(v['labels'],expected) and np.array_equal(v['weights'],weights) and np.array_equal(v['sample_indices'],ii) and v['arguments'] is not None and not v['fit_ready'] and not v['fit_allowed'] and v['reference_only'] and v['native_book'] is None
        assert v['features'].shape[1]==model(D('LN30')/(n+'.lgb')).num_feature()
    assert set(expected)=={0,1,2,3,4},np.bincount(expected,minlength=5)
    # Scratch files may be removed; retained mapped view still valid.
    last=clock[-1].copy()
assert np.array_equal(clock[-1],last)
receipt=dict(quote_rows=len(q),original_clock_rows=len(clock),native_scanner_continuous=True,original_half_second_candidates=len(t),source_archive_sha256=pin,source_reference_rows=len(a),source_role_class_counts=np.bincount(expected,minlength=5).tolist(),source_role_sample_rows=len(ii),original_heads={n:dict(width=v['features'].shape[1],rounds=v['rounds'],fit_bound=v['arguments'] is not None) for n,v in jobs.items()},disk_backed_stdout=True,fit_called=False,authority_changed=False,native_role_identity_fabricated=False,full_receiver_replay=False)
(W/'ln30_source_roles_transport_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
