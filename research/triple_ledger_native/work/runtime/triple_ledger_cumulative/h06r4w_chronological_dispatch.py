"""4W original previous-month fit and two-month teacher chronology.
Native book inputs never borrow historical reference coefficients. No fitting.
"""
from h06r4w_event_dispatch import MemoryBinding, MemoryState
from h06r4w_pretraining import MemoryContractSource
from h06r4v_event_connection import (TeacherBinding,TeacherIdentity,TeacherState,FitIdentity,frozen_bank,calibrate_original,ro,U,LAT,CF,D)
import numpy as np
import pandas as pd


def native_rows(rec,key,peer):
    rows=[(b if peer else a,ready) for _,a,b,ready in rec.read(key,rec.cutoff) if (b if peer else a) is not None]
    if not rows:return None,None
    rows.sort(key=lambda r:(r[0]['fill'],r[1]));ps=[p for p,_ in rows]
    assert all(p['observation_provenance']=='native_memory_event' for p in ps)
    lane=(key,'peer' if peer else 'own')
    z={k:np.concatenate([p['native_inputs'][k] for p in ps]) for k in ps[0]['native_inputs']}
    # A prior native policy owns its own recurrence. Absent such a state,
    # the observed book recurrence is the explicit cold-start input.
    z['mem']=np.stack([p.get('native_memory_advisory',{}).get(lane,{}).get('memory',p['observed_memory']) for p in ps])
    return z,np.array([r for _,r in rows],'i4')


def native_teacher(rec,key,peer,decision_month,*,complete_population=False):
    z,ready=native_rows(rec,key,peer)
    if z is None:return None
    src=rec.source;t=key[2:] if peer else key[:2]
    if complete_population and rec.cutoff!=len(src.q)-1:raise ValueError('4W incomplete native quote frontier')
    assert np.all(ready<rec.cutoff)
    return TeacherBinding(TeacherIdentity('native',key,'peer' if peer else 'own',t,src.month,decision_month,rec.cutoff),z,complete_population)


def native_fold(rec,key,peer,decision_month,teacher=None,*,complete_population=False):
    src=rec.source
    if src.month+1!=decision_month:raise ValueError('4W original previous month required')
    z,ready=native_rows(rec,key,peer)
    if z is None:return None
    days=np.unique(src.sample(CF[0])['t']//86400000);split=int(days[int(.65*len(days))]*86400000)
    mask=(z['t']+32000<split)&(src.q['t'][ready]<split);cal=z['t']>=split
    t=key[2:] if peer else key[:2]
    if complete_population and rec.cutoff!=len(src.q)-1:raise ValueError('4W incomplete native quote frontier')
    return MemoryBinding(FitIdentity('native',key,'peer' if peer else 'own',t,'memory',decision_month,rec.cutoff),z,mask,teacher,src.month,complete_population,cal)


def source_fold(src,prior,older,side):
    m=src.month;assert prior.month==m-1
    teacher=tb=None
    if m>=3:
        assert older.month==m-2
        z=older.sample('source');z={k:v[z['s']==side] for k,v in z.items()}
        i=TeacherIdentity('source',(-1,side),'reference',(-1,side),older.month,m,len(older.q)-1)
        tb=TeacherBinding(i,z,True);bank={k:v for k,v in src.teacher_bank.items() if k[0]//2==side}
        assert {(p['group'],p['action']) for p in tb.jobs if p['enabled']}==set(bank)
        teacher=TeacherState(i,frozen_bank(bank,(34,),side))
    else:assert older is None and not src.teacher_bank
    z,*_=prior.memory_sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000)
    z={k:v[z['s']==side] for k,v in z.items()};mask=z['t']+32000<split;cal=z['t']>=split
    i=FitIdentity('source',(-1,side),'reference',(-1,side),'memory',m,len(prior.q)-1)
    b=MemoryBinding(i,z,mask,teacher,prior.month,True,cal)
    bank={k:v for k,v in src.bank['memory'].items() if k[0]//2==side}
    assert {(p['group'],p['action']) for p in b.jobs if p['enabled']}==set(bank)
    return b,tb,MemoryState(i,teacher,frozen_bank(bank,(67,2),side))


def verify_source_fold(src,prior,older):
    heads=teachers=blocked=coords=0
    z,*_=prior.memory_sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000)
    for side in (0,1):
        b,t,state=source_fold(src,prior,older,side);p=b.predict(state,b.z)
        np.testing.assert_array_equal(p,U['predict'](b.z,'memory',src.teacher_bank,src.bank['memory']))
        coords+=p.size;heads+=len(state.bank);teachers+=0 if t is None else len(state.teacher.bank)
        for obj in (b,t):
            if obj is None:continue
            try:obj.fit();raise AssertionError('training unlocked')
            except PermissionError:blocked+=1
    gates,rows=calibrate_original(z,U['predict'](z,'memory',src.teacher_bank,src.bank['memory']),z['t']>=split,prior)
    archive=pd.read_csv(D/f'cal_{src.month}.csv');archive=archive[archive['mode']=='memory']
    assert len(rows)==len(archive)==10
    for a,r in zip(rows,archive.to_dict('records')):
        for k,v in a.items():assert v==r[k],(src.month,k,v,r[k])
    assert gates==src.gates['memory']
    return dict(month=src.month,source_heads=heads,teacher_heads=teachers,forecast_coordinates=coords,calibration_rows=len(rows),gates=gates,blocked_fits=blocked)


def verify_native_folds(rec):
    plans=teachers=blocked=missing=0
    for key in rec.histories:
        for peer in (False,True):
            if peer and key[2]<0:continue
            b=native_fold(rec,key,peer,rec.source.month+1)
            if b is None:continue
            assert not (b.mask&b.calibration_mask).any();plans+=1;missing+=not b.teacher_available
            if not b.teacher_available:assert not b.jobs
            t=native_teacher(rec,key,peer,rec.source.month+2);assert t is not None;teachers+=1
            for obj in (b,t):
                try:obj.fit();raise AssertionError('training unlocked')
                except PermissionError:blocked+=1
    return dict(native_fold_plans=plans,native_teacher_plans=teachers,blocked_native_fold_fits=blocked,missing_native_prior_teacher_plans=int(missing),complete_native_frontier=False)
