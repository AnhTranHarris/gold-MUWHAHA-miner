"""No-fit native calibration transport and original request consumer QA.
Use the existing genuine protected February native lifecycle fixture.
"""
from pathlib import Path
W=Path(__file__).resolve().parent
s=(W/'test_h06r4r_native.py').read_text()
marker=' st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d);'
assert s.count(marker)==1
addition=''' from h06r4r_complete_calibration import CompleteDispatch, CompleteNativeBank, original_requests, NativeCalibration, _ORIGINAL, LAT, ROLES
 dispatch=CompleteDispatch(receiver)
 next_source=EconomicSource(__import__('h06r4q_pretraining').RaceSource(raw/'month03.bin',3))
 fold=dispatch.fold(next_source)
 solver=np.linalg.solve
 def deny(*a,**k):raise AssertionError('solver invoked during pretraining')
 np.linalg.solve=deny
 checks=0;contracts=0;locks=0;request_checks=0;later=[];seen=set();book_sides=set()
 try:
  for key in receiver.histories:
   for peer in (False,True):
    for trace_only in (False,True):
     c=fold.calibration_contract(key,peer,trace_only)
     if c is None:continue
     z,hm,em,cm,score=c;contracts+=1;teacher=key[2:4] if peer else key[:2];book_sides.add(teacher)
     assert not (hm&em).any() and not (em&cm).any()
     later.append((int(hm.sum()),int(em.sum()),int(cm.sum())))
     # Original frozen reference scores only. Never create native learned state.
     ap,sp=source4r.forecasts(z);mask=np.ones(len(z['f']),bool)
     for mode in (MODES[-1],) if trace_only else MODES[:-1]:
      p=_ORIGINAL['policy'](z,mode,ap,sp,source4r.bank.get(mode,{}));req=original_requests(z,p,source4r.gates,mode)
      assert set(req)=={'profit','loss','profit_shadow','loss_shadow','combined'}
      for role in ROLES:
       np.testing.assert_array_equal(req[role],_ORIGINAL['decide'](z,p,source4r.gates[mode+'_'+role],role));request_checks+=len(req[role])
       # Exercise original thresholds as fixed diagnostic probes, not optimization.
       for th in (0,10,25,50,100):
        rr=_ORIGINAL['decide'](z,p,th,role)
        for lat in LAT:
         r=score.score(score.q,score.gap,z,rr,mask,lat)
         v,k,e=score.grade(score.q,score.gap,z['f'],z['s'],rr,lat);b,bk,be=score.grade(score.q,score.gap,z['f'],z['s'],z['r'],lat)
         common=k&bk;assert r['delta_cents']==int(sum(int(x)-int(y) for x,y,ok in zip(v,b,common) if ok));assert r['lost_known']==sum(bool(x and not y) for x,y in zip(bk,k));assert r['changed']==sum(int(x)!=int(y) for x,y in zip(rr,z['r']));checks+=1
      # Baseline for virtual teacher is the signed native witnessed extremum.
      if teacher[0]!=0:
       v,k,e=score.grade(score.q,score.gap,z['f'],z['s'],z['r'],0);np.testing.assert_array_equal(v,z['observed_cash']*(-1 if teacher[0]==2 else 1));assert k.all();np.testing.assert_array_equal(e,z['exit'])
    try:fold.fit(key,peer)
    except PermissionError:locks+=1
    else:raise AssertionError('training not locked')
  assert len(book_sides)==6 and contracts>0 and checks>0 and locks==60
 finally:np.linalg.solve=solver
 calibration_report=dict(contracts=contracts,scalar_score_checks=checks,original_role_request_checks=request_checks,lock_rejections=locks,book_sides=sorted(book_sides),hazard_lane_paths=sum(x[0] for x in later),economic_lane_paths=sum(x[1] for x in later),calibration_lane_paths=sum(x[2] for x in later),new_fits=0,authority_changed=False)
'''
s=s.replace(marker,addition+marker)
marker2=" (W/'h06r4r_native_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result),flush=True)"
assert s.count(marker2)==1
s=s.replace(marker2," result.update(status='PASS_FOCUSED_NATIVE_CALIBRATION_TRANSPORT',calibration=calibration_report);(W/'h06r4r_complete_calibration_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result),flush=True)")
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
