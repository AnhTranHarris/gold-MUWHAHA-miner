"""Combined H04–H06 ordinary-engine connection witness. No training."""
from pathlib import Path
import os,sys
W=Path(__file__).resolve().parent
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
p=W/'test_trail_native.py';src=p.read_text();src=src[:src.index('results=[]\nfor month')]
src=src.replace("str(W/'engine_aovl.so')","str(W/'engine_aovl_pretraining_lifecycle.so')").replace("str(W.parent/'TL_PLERCI_CANDIDATE/engine_aovl_source_state_research.so')","str(W/'engine_aovl_pretraining_teacher.so')")
src=src.replace("assert B(lib,'hg_hft_lifecycle_enable',[P])(h);assert B(lib,'hg_plerci_enable',[P])(h)","pass")
exec(compile(src,str(p),'exec'))
from lifecycle_ordinary_consumers import activate,NativeLifecycleBookInputs
month=2;capital=500;lev=500
raw=W.parent/'tl_range05_scratch/raw';q=np.fromfile(raw/'month02.bin',QT,count=60000);n=len(q)
z=dict(np.load(W/'original_hft/watchdog_fixture_2.npz'));e=dict(np.load(D/'watchdog_forecast_2.npz'));f=z['f'];s=z['s'];entry=np.load(D/'watchdog_entry_2.npy')
assert hashlib.sha256(q.tobytes()).hexdigest()==json.loads((D/'watchdog_fixture_receipt.json').read_text())['quote_prefix_sha256']
handles=[]
try:
 h,k=config(new,month,capital,lev,q,f,z,e,entry,1,None);handles.append((new,h));obs=run(new,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);assert len(shadow)>0
 B(new,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((old,h));baseline=run(old,h,k,n)
 B(old,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((new,h));activate(new,h);candidate=run(new,h,k,n);exact_run(baseline,candidate)
 st,o,d,*_=candidate;assert sum(o[:,5])==round(st[0]-capital*100)
 previous=json.loads((W/'h02_native_receipt.json').read_text());assert int(d[1])==previous['closed']==214
 book=NativeLifecycleBookInputs(new,h,f,s)
 from h06r4p_pretraining import connect_h06r4p_native
 source,trace,report=connect_h06r4p_native(new,h,book,raw/'month02.bin',month,n-1)
 checks=0
 for key in trace.histories:
    assert trace.read(key,n-1),key
    for r in trace.target_inputs(key,n-1):
        a,b=r['own_trace'],r['peer_trace'];assert tuple(r['own_evidence'][4:6])==key[:2] and a['side']==key[1];assert a['fill']==r['identity'][1] and a['decision']==a['fill']-1
        assert source.at(a['fill'],a['side'],a['ready']) is None
        assert not any(x[0] is r['identity'] for x in trace.read(key,r['ready']))
        assert a['fallback'] and np.isnan(a['score']) and np.isnan(a['direct']).all();assert not a['legacy_masks'].flags.writeable
        assert r['own_objective']==(-r['own_signed_cash'] if key[0]==2 else r['own_signed_cash'])
        if b is not None:assert b['side']==key[3] and tuple(r['peer_evidence'][4:6])==key[2:] and b['fill']==a['fill']
        checks+=1
    assert next(trace.source_read(key,n-1))['side']==key[1]
 from h06r4q_pretraining import connect_h06r4q_native,ORIGINS,NA,O
 race_source,race,race_report=connect_h06r4q_native(new,h,book,raw/'month02.bin',month,n-1,o,source)
 checks_q=own_q=peer_q=events=unknown=0;book_counts={};observed_codes=set()
 for key in race.histories:
    assert race.read(key,n-1),key
    assert next(race.source_read(key,'R99 broad',n-1))['x'].shape[-1]==12
    for inp in race.target_inputs(key,n-1):
        assert not any(x[0] is inp['identity'] for x in race.read(key,inp['ready']));checks_q+=1
        for label,sidekey in [('own',key[:2]),('peer',key[2:])]:
            v=inp[label]
            if v is None:assert label=='peer' and key[2]<0;continue
            e=v['evidence'];assert tuple(e[4:6])==sidekey and e[1]==inp['identity'][1]
            assert v['signed_cash']==e[9] and v['objective']==(-e[9] if sidekey[0]==2 else e[9]);assert not v['labels'].flags.writeable
            assert np.all(v['event']<v['boundary']) and np.all(v['event']<inp['ready']);assert v['labels'].shape==(len(v['event']),3,3,4)
            if sidekey[0]==0:assert v['boundary_is_actual_request'] and v['boundary']==o[int(e[0]),2] and v['exit']==o[int(e[0]),1]
            else:assert not v['boundary_is_actual_request'] and v['boundary']==v['exit']
            events+=len(v['event']);z=v['labels'];codes=z[:,:,:,0];observed_codes.update(map(int,np.unique(codes)));unknown+=int((codes==3).sum());assert np.all(z[codes==3,1:]==NA);assert np.all(z[codes==0,1:]==NA)
            if label=='own':own_q+=1
            else:peer_q+=1
            book_counts[str(sidekey)]=book_counts.get(str(sidekey),0)+1
 from h06r4r_pretraining import connect_h06r4r_native,MODES,EconomicSource
 source4r,receiver,report4r=connect_h06r4r_native(race_source,race)
 prior4r=EconomicSource(__import__('h06r4q_pretraining').RaceSource(raw/'month01.bin',1));lane_counts={};mode_counts={};args_count=0;native_rows=0;missing_trace=0;source_groups=0
 for key in receiver.histories:
    rows=receiver.read(key,n-1);assert rows;lane_counts[str(key)]=len(rows)
    sj=list(receiver.source_learner_arguments(key,prior4r));assert len(sj)==18 and all(j['group']//3==key[1] and j['reference_only'] for j in sj);source_groups+=len(sj)
    for inp in receiver.target_inputs(key,n-1):
        assert not any(x[0] is inp['identity'] for x in receiver.read(key,inp['ready']))
        for typ,sidekey in [('own',key[:2]),('peer',key[2:])]:
            pp=inp[typ]
            if pp is None:assert typ=='peer' and key[2]<0;continue
            assert (pp['book'],pp['side'])==sidekey;assert np.all(pp['event']<inp['ready']);assert pp['hazard_target'].shape==(len(pp['event']),54);assert pp['alternative_signed_cash'].shape==(len(pp['event']),3);assert pp['race']['signed_cash']==pp['baseline_signed_cash'][0];assert not pp['basis'].flags.writeable
            for md,xx in pp['features'].items():
                assert len(xx)==len(pp['event'])==len(pp['frozen_scores'][md]);assert set(pp['reference_requests'][md])=={'profit','loss','profit_shadow','loss_shadow','combined'};mode_counts[md]=mode_counts.get(md,0)+len(xx)
            if pp['trace'] is None:missing_trace+=1
            else:assert pp['trace'].shape==(len(pp['event']),16)
            native_rows+=1
    for peer in (False,True):
        jobs=list(receiver.learner_arguments(key,n-1,peer));args_count+=len(jobs)
        if peer and key[2]<0:assert not jobs
        else:
            assert set(x['mode'] for x in jobs)==set(('hazard',)+MODES),key
            assert all(len(x['x'])==len(x['y']) and len(x['y'])>0 and not x['x'].flags.writeable for x in jobs)
 from h06r4s_pretraining import connect_h06r4s_native,combine,CONFIGS
 source4s,transfer,report4s=connect_h06r4s_native(source4r,receiver)
 assert set(transfer.histories)==set(receiver.histories)
 native_counts={};native_changed=0;native_missing=0;source_lanes=0;source_paths=0
 for key in transfer.histories:
    rows=transfer.read(key,n-1);assert rows;native_counts[str(key)]=len(rows)
    for origin in CONFIGS:
        block=next(transfer.source_read(key,origin,n-1));assert np.all(block['side']==key[1]);assert np.all(block['ready']<n-1);assert block['reference_only'];source_lanes+=1;source_paths+=len(block['side'])
        assert ('trace_race_loss' in block['requests'])==(origin==CONFIGS[0])
    for inp in transfer.target_inputs(key,n-1):
        assert not any(x[0] is inp['identity'] for x in transfer.read(key,inp['ready']))
        for label,sidekey in [('own',key[:2]),('peer',key[2:])]:
            pp=inp[label]
            if pp is None:assert label=='peer' and key[2]<0;continue
            assert (pp['book'],pp['side'])==sidekey;assert pp['fill']==inp['identity'][1];assert pp['ready']<=inp['ready'];assert pp['reference_only'];assert pp['actual_request']==(sidekey[0]==0)
            rr=pp['requests'];ref=rr['reference'];a=rr['ledger_race_profit'];b=rr['trace_race_loss'];c=rr['cooperation'];assert a<=ref
            if b is None:assert c is None and not pp['trace_available'];native_missing+=1
            else:assert b<=ref and c==combine(ref,a,b)
            for name,off in rr.items():
                if off is None:assert pp['hypothetical'][name] is None;continue
                native_changed+=int(off!=ref);hp=pp['hypothetical'][name];assert hp['signed_cash'].shape==hp['known'].shape==(3,);assert not hp['signed_cash'].flags.writeable
                np.testing.assert_array_equal(hp['objective'],(-1 if sidekey[0]==2 else 1)*hp['signed_cash'])
 st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d);assert B(new,'hg_event_read',[P,P,P,P])(h,ptr(st1),ptr(o1),ptr(d1));np.testing.assert_array_equal(st1,st);np.testing.assert_array_equal(o1,o);np.testing.assert_array_equal(d1,d)
 result=dict(status='PASS_H06R4S_NATIVE_FIXTURE',quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),predecessor_execution_parity=True,report=report4s,lane_counts=native_counts,source_lane_origin_connections=source_lanes,source_path_deliveries=source_paths,native_changed_request_deliveries=native_changed,missing_trace_deliveries=native_missing,fit_called=False,authority_changed=False,scope='focused February protected native fixture; full historical source replay separately verified')
 (W/'h06r4s_native_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
