"""Bind the unchanged independent loss heads to any authenticated later offer tape.
Only original C43–51 adviser assembly; no estimation or calibration is invoked.
"""
from pathlib import Path
import json
import numpy as np
from .triple_handoff import digest, LossHandoff
from .source import NativeHandoff

def build(route_path, dual_path, quote_path, prior_receipt, output):
    route_path,dual_path,quote_path,prior_receipt,output=map(Path,(route_path,dual_path,quote_path,prior_receipt,output))
    route=json.loads(route_path.with_suffix('.json').read_text());prior=json.loads(prior_receipt.read_text())
    qsha=digest(quote_path)
    if route['data_sha256']!=digest(route_path) or route['quote_sha256']!=qsha or route['new_fit'] is not False:raise ValueError('invalid original route publication')
    if prior['independent_loss_bank'] is not True or prior['no_new_fit'] is not True or int(prior['month'])>int(route['month']):raise ValueError('invalid prior loss lineage')
    if route['source_model_sha256'][2:]!=[prior['loss_model_sha256'],prior['loss_r61_model_sha256']]:raise ValueError('loss head identity mismatch')
    if route.get('loss_model_source_receipt_sha256',digest(prior_receipt))!=digest(prior_receipt):raise ValueError('prior source receipt mismatch')
    q=np.memmap(quote_path,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')
    with np.load(route_path,allow_pickle=False) as z:f,dt,val,valid,cut=(z[k] for k in ('f','decision_ms','value','valid','loss_fit_end_ms'))
    with np.load(dual_path,allow_pickle=False) as z:
        d=NativeHandoff(dual_path,f,mode=0);parent=z['parent'];state=z['original_state'];group=z['group']
    if not np.array_equal(dt,q['t'][f-1]) or np.any(cut!=int(prior['prior_cutoff_ms'])):raise ValueError('invalid frozen cutoff')
    # Original native nine advisers, as in recover_july_full_entry.py; loss objective
    # uses its own raw predictions, never copied dual predictions.
    n=len(f);v=val[:,2];m=valid[:,2];eligible=dt>cut
    required=m[:,:,:38]
    if not np.all(required[eligible]) or np.any(m[~eligible]):raise ValueError('incomplete or premature frozen source')
    raw=v[:,:,3:31].reshape(n,2,7,4);direct=raw[:,:,:,0]+4*(raw[:,:,:,1]-.805011*raw[:,:,:,2])-.15*raw[:,:,:,3]
    advice=np.full((n,7,9),np.nan,'f4');advice[:,:,0]=np.tanh(direct[:,1]-direct[:,0]);advice[:,:,1]=(.65*(np.clip(v[:,1,1],0,1)-np.clip(v[:,0,1],0,1))+.35*np.tanh(v[:,1,0]-v[:,0,0]))[:,None];advice[:,:,2]=(v[:,1,2]-v[:,0,2])[:,None];advice[:,:,3]=np.where(parent<0,0,2*parent-1)[:,None];advice[:,:,4]=np.tanh(v[:,1,31:38]-v[:,0,31:38])
    r61=eligible & m[:,:,52:56].all(axis=(1,2));advice[r61,:,5:]=v[r61,0,None,52:56];advice[~eligible]=np.nan
    output.parent.mkdir(parents=True,exist_ok=True)
    # An uncalibrated Mode5 table is not silently enabled. Other modes preserve
    # the original NaN availability masks and unchanged native computation.
    np.savez_compressed(output,f=f,decision_ms=dt,advice=advice,original_state=state,group=group,legacy=np.tile(np.array([0,1],'i1'),(n,1)),available=eligible.astype('u1'),trained_before_ms=cut)
    receipt=dict(month=route['month'],full_offer_count=n,quote_sha256=qsha,data_sha256=digest(output),objective='maximum-loss-severity',population='complete-original-offer-universe',availability='prior-only-no-outcome-selection',independent_loss_bank=True,loss_model_sha256=prior['loss_model_sha256'],loss_r61_model_sha256=prior['loss_r61_model_sha256'],loss_model_source_month=prior['month'],loss_model_source_receipt_sha256=digest(prior_receipt),prior_cutoff_ms=int(prior['prior_cutoff_ms']),eligible_r99=int(eligible.sum()),eligible_r61=int(r61.sum()),loss_legacy_calibrated=False,no_new_fit=True)
    output.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n');LossHandoff(output,f,q,mode=16,quote_sha256=qsha,profit_bank=dual_path);return receipt
