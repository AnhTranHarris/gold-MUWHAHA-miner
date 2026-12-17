"""Run the protected 4R native fixture and exercise actual new dispatch.
No parent receipt or model is rewritten. No fitting permitted in this test.
"""
from pathlib import Path
W=Path(__file__).resolve().parent
s=(W/'test_h06r4r_native.py').read_text()
marker=' st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d);'
assert s.count(marker)==1
addition=''' from h06r4r_learner_dispatch import NativeDispatch, OriginalSourceFold, RidgeState, NativeFold, _ORIGINAL
 dispatch=NativeDispatch(receiver)
 old_solve=np.linalg.solve
 def forbidden_solve(*a,**k):raise AssertionError('unauthorized fitting reached solver')
 np.linalg.solve=forbidden_solve
 try:
    binding_report=dispatch.capture(n-1,prior4r)
    assert binding_report['native_bound']==args_count==810 and binding_report['source_bound']==source_groups==540
    assert binding_report['lanes']==30 and binding_report['unique_native_paths']==len(receiver.cache)
    fold=OriginalSourceFold(source4r,prior4r)
    assert fold.a<fold.b and not (fold.hazard_mask & fold.fit_mask).any() and not (fold.fit_mask & fold.calibration_mask).any()
    try:fold.fit()
    except PermissionError:pass
    else:raise AssertionError('source training unlocked')
    lock_rejections=0
    for j in (*dispatch.native.values(),*dispatch.reference.values()):
        try:j.fit()
        except PermissionError:lock_rejections+=1
        else:raise AssertionError('ridge training unlocked')
    # Reuse only ORIGINAL archived weights for source-domain prediction. No
    # native state is populated from historical reference heads.
    source_prediction_checks=0;cross_rejections=0
    for j in dispatch.reference.values():
        name=j.identity.origin if j.identity.mode=='hazard' else j.identity.mode
        co=source4r.bank.get(name,{})
        if j.identity.group not in co or not len(j.x):continue
        w=co[j.identity.group];state=RidgeState(j.identity,w)
        np.testing.assert_array_equal(j.predict(state,j.x),_ORIGINAL['pred'](j.x,w));source_prediction_checks+=len(j.x)
        other=next((v for v in dispatch.native.values() if v.identity.mode==j.identity.mode and v.identity.group==j.identity.group),None)
        if other is not None:
            try:other.predict(state,other.x)
            except ValueError:cross_rejections+=1
            else:raise AssertionError('source state assigned to native recipient')
    assert lock_rejections==1350 and source_prediction_checks>0 and cross_rejections>0
    next4r=EconomicSource(__import__('h06r4q_pretraining').RaceSource(raw/'month03.bin',3))
    native_fold=NativeFold(dispatch,next4r);fold_plans=[];native_fold_rejections=0
    assert not native_fold.complete_frontier
    for key in receiver.histories:
        for peer in (False,True):
            plan=native_fold.plan(key,peer)
            if peer and key[2]<0:assert plan is None;continue
            assert plan and plan['paths']>0 and plan['events']>0 and not plan['complete_frontier'];fold_plans.append(plan)
            try:native_fold.fit(key,peer)
            except PermissionError:native_fold_rejections+=1
            else:raise AssertionError('native chronological fit unlocked')
    assert len(fold_plans)==54==native_fold_rejections
    consumer_reads=0
    for key in receiver.histories:
        for peer in (False,True):
            for packet in dispatch.consume_native(key,n-1,peer):
                assert packet['ready']<n-1 and packet['inference'] is None and not packet['native_state_available']
                assert packet['teacher']==(key[2:4] if peer else key[:2]);consumer_reads+=1
    assert consumer_reads==native_rows
 finally:np.linalg.solve=old_solve
 from h06r4s_pretraining import connect_h06r4s_native
 _,transfer,transfer_report=connect_h06r4s_native(source4r,receiver)
 from h06r4t_pretraining import connect_h06r4t_native
 r61,r61_receiver,r61_report=connect_h06r4t_native(new,h,book,raw/'month02.bin',month,n-1)
 from h06r4u_pretraining import connect_h06r4u_native
 _,contract,contract_report=connect_h06r4u_native(r61_receiver,o)
 from h06r4v_pretraining import connect_h06r4v_native
 _,ledger_contract,ledger_report=connect_h06r4v_native(contract,source,r61)
 from h06r4w_pretraining import connect_h06r4w_native
 _,memory,memory_report=connect_h06r4w_native(ledger_contract)
 from h06r4x_pretraining import connect_h06r4x_native
 _,full,full_report=connect_h06r4x_native(memory,o)
 assert set(receiver.histories)==set(transfer.histories)==set(full.histories)
 assert all(full.read(key,n-1) for key in full.histories)
 binding_report['downstream_native_consumers']=['4S','4T','4U','4V','4W','4X'];binding_report['4X_report']=full_report
 binding_report.update(lock_rejections=lock_rejections,source_prediction_checks=source_prediction_checks,cross_domain_state_rejections=cross_rejections,original_source_fold_callable_bound=True,native_chronological_fold_plans=fold_plans,native_fold_lock_rejections=native_fold_rejections,native_consumer_reads=consumer_reads)
'''
s=s.replace(marker,addition+marker)
marker2=" (W/'h06r4r_native_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result),flush=True)"
assert s.count(marker2)==1
s=s.replace(marker2," result.update(status='PASS_H06R4R_LEARNER_DISPATCH_PRETRAINING',dispatch=binding_report);(W/'h06r4r_dispatch_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result),flush=True)")
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
