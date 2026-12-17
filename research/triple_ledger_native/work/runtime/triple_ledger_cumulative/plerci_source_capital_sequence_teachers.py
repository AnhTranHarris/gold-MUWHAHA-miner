"""Shared exact original preceding-month PLERCI08–09 and 11 teacher source.
All calls deferred. Source domain is corrected-side V3, not native accounts.
"""
from functools import partial
import numpy as np
import lightgbm as lgb
from plerci_opportunity_teacher_connection import source_entry,W,qload,restore,DeferredCall,LGB_FIT,cadence,weights,K
from plerci_recovery_connection import historical_source
from plerci_sequence_connection import S,ptr,TAB,TRANSITION_PARAMS,FrozenSequenceBank
from plerci_capital_connection import UTILITY

def original_capital_sequence_bindings(forward_month):
    m=forward_month-1;q=qload(m);cut=int(qload(forward_month)['t'][0]);v=restore(m);f=np.ascontiguousarray(v['fill_ordinal'],'i4');s=np.ascontiguousarray(v['correct_side'],'i1');a=historical_source(m);ids=a['ids'];j=np.ascontiguousarray(a['j'],'i4');off=np.r_[0,np.cumsum(np.bincount(ids,minlength=len(f)),dtype='i4')].astype('i4');xx=np.empty((len(j),42),'f4');lab=np.full((len(j),6),15,'u1');S.prefix(ptr(q),ptr(f),ptr(s),len(f),ptr(off),ptr(j),ptr(xx));S.labels(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(off),ptr(j),ptr(lab));X=np.column_stack([a['X'],xx]).astype('f4');assert X.shape==(len(j),125) and np.isfinite(X).all() and lab.max()<=15
    end=a['end'][ids];y=a['y'];valid=a['valid']&(end<cut)&(q['t'][f[ids]]+26500<cut);w=weights(ids[valid]);seq={}
    for d in range(3):
        tb=TAB[d][lab[:,2]];tr=valid&(tb[:,0]>=0);dataset=lgb.Dataset(np.column_stack([X[tr],tb[tr,0]]).astype('f4'),label=tb[tr,1],weight=weights(ids[tr]));seq[f'transition_{d}']=DeferredCall.bind(lgb.train,dict(TRANSITION_PARAMS,num_class=4 if d==0 else 3),dataset,12,prior_role='original-V3-source-grammar')
    ts=((y[:,:3]-y[:,3:6]).mean(1),(np.minimum(y[:,:3],0)-np.minimum(y[:,3:6],0)).mean(1),(np.maximum(y[:,3:6]-y[:,:3],0)*(y[:,3:6]>=5)).mean(1));Z=X[valid];
    for k,t in enumerate(ts):seq[f'direct_{k}']=DeferredCall.bind(partial(LGB_FIT,rounds=26),Z,t[valid],w,prior_role='original-V3-source-direct')
    # Exact earlier-trained frozen transition model; no predictions from the
    # current/forward month and no substitution for independent native priors.
    if m>=2:
        bank=FrozenSequenceBank(m);prob=bank.probability(Z,bank.models['transition']);J=np.column_stack([Z,prob]).astype('f4')
        for k,t in enumerate(ts):seq[f'joint_{k}']=DeferredCall.bind(partial(LGB_FIT,rounds=26),J,t[valid],w,prior_role='original-V3-source-earlier-fold-grammar')
    ve=a['valid']&(np.maximum(end,q['t'][f[ids]]+30000)<cut);A=np.column_stack([X[ve],cadence(q,j[ve],s[ids[ve]])]).astype('f4');assert A.shape[1]==163;wv=weights(ids[ve]);ex={i:DeferredCall.bind(partial(LGB_FIT,rounds=20),A,(UTILITY(y[ve,:3]+k)-UTILITY(y[ve,3:6]+k)).mean(1),wv,prior_role='original-V3-source-exit-utility') for i,k in enumerate(K)};ex['gap']=DeferredCall.bind(partial(LGB_FIT,objective='binary',rounds=18),A,y[ve,10].astype('f4'),wv,prior_role='original-V3-source-exit-gap')
    z=source_entry(m);vi=z['valid']&(z['end']<cut);B=z['X'][vi];wi=weights(np.flatnonzero(vi));en={i:DeferredCall.bind(partial(LGB_FIT,rounds=20),B,UTILITY(z['signed'][vi]+k).mean(1)-UTILITY(k),wi,prior_role='original-V3-source-entry-utility') for i,k in enumerate(K)};en['gap']=DeferredCall.bind(partial(LGB_FIT,objective='binary',rounds=18),B,z['gap'][vi].astype('f4'),wi,prior_role='original-V3-source-entry-gap')
    return dict(sequence=seq,exit=ex,entry=en),dict(source_month=m,forward_month=forward_month,sequence_rows=int(valid.sum()),exit_rows=int(ve.sum()),entry_rows=int(vi.sum()),sequence_bindings=len(seq),exit_bindings=len(ex),entry_bindings=len(en),exit_gap_positive=int(y[ve,10].sum()),entry_gap_positive=int((z['gap'][vi]>0).sum()),fit_called=False,scope='complete original earlier-month source reference, not native independent teacher')
if __name__=='__main__':
    import json
    rows=[]
    for m in (3,4):
        a,r=original_capital_sequence_bindings(m);assert r['sequence_bindings']==9 and r['exit_bindings']==5 and r['entry_bindings']==5;print(json.dumps(r),flush=True);rows.append(r);del a
    (W/'plerci_source_capital_sequence_teacher_receipt.json').write_text(json.dumps(rows,indent=2)+'\n')
