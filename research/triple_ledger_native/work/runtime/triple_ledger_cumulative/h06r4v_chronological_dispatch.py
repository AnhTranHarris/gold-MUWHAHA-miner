"""Original earlier-month teacher and ledger fit interfaces, kept separate from native state."""
from h06r4v_event_connection import *
import pandas as pd

def native_rows(rec,key,peer):
    rows=[(b if peer else a,ready) for _,a,b,ready in rec.read(key,rec.cutoff) if (b if peer else a) is not None]
    if not rows:return None,None
    rows.sort(key=lambda r:(r[0]['fill'],r[1]));ps=[p for p,_ in rows];assert all(p['observation_provenance']=='native_ledger_contract_event' for p in ps)
    return {k:np.concatenate([p['native_inputs'][k] for p in ps]) for k in ps[0]['native_inputs']},np.array([r for _,r in rows],'i4')

def native_teacher(rec,key,peer,decision_month,*,complete_population=False):
    z,ready=native_rows(rec,key,peer)
    if z is None:return None
    src=rec.source;t=key[2:] if peer else key[:2];assert np.all(ready<rec.cutoff)
    i=TeacherIdentity('native',key,'peer' if peer else 'own',t,src.month,decision_month,rec.cutoff)
    if complete_population and rec.cutoff!=len(src.q)-1:raise ValueError('4V incomplete native quote frontier')
    return TeacherBinding(i,z,complete_population)

def native_fold(rec,key,peer,decision_month,teacher=None,*,complete_population=False):
    src=rec.source
    if src.month+1!=decision_month:raise ValueError('4V original previous month required')
    z,ready=native_rows(rec,key,peer)
    if z is None:return None
    days=np.unique(src.sample(CF[0])['t']//86400000);split=int(days[int(.65*len(days))]*86400000);mask=(z['t']+32000<split)&(src.q['t'][ready]<split);cal=z['t']>=split
    t=key[2:] if peer else key[:2];i=FitIdentity('native',key,'peer' if peer else 'own',t,'ledger',decision_month,rec.cutoff)
    if complete_population and rec.cutoff!=len(src.q)-1:raise ValueError('4V incomplete native quote frontier')
    return LedgerBinding(i,z,mask,teacher,src.month,complete_population,cal),ro(cal)

def source_fold(src,prior,older,side):
    m=src.month;assert prior.month==m-1
    teacher=tb=None
    if m>=3:
        assert older.month==m-2
        z=older.sample('source');z={k:v[z['s']==side] for k,v in z.items()};i=TeacherIdentity('source',(-1,side),'reference',(-1,side),older.month,m,len(older.q)-1)
        tb=TeacherBinding(i,z,True);bank={k:v for k,v in src.teacher_bank.items() if k[0]//2==side};assert {(p['group'],p['action']) for p in tb.jobs if p['enabled']}==set(bank);teacher=TeacherState(i,frozen_bank(bank,(34,),side))
    else:assert older is None and not src.teacher_bank
    z=prior.sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000);z={k:v[z['s']==side] for k,v in z.items()};mask=z['t']+32000<split;cal=z['t']>=split
    i=FitIdentity('source',(-1,side),'reference',(-1,side),'ledger',m,len(prior.q)-1);b=LedgerBinding(i,z,mask,teacher,prior.month,True,cal)
    bank={k:v for k,v in src.bank['ledger'].items() if k[0]//2==side};assert {(p['group'],p['action']) for p in b.jobs if p['enabled']}==set(bank)
    return b,tb,LedgerState(i,teacher,frozen_bank(bank,(59,2),side)),ro(cal)

def verify_source_fold(src,prior,older):
    rows={};heads=teachers=blocked=coords=0;full_z=prior.sample(CF[0]);days=np.unique(full_z['t']//86400000);split=int(days[int(.65*len(days))]*86400000)
    for side in (0,1):
        b,t,state,cal=source_fold(src,prior,older,side);z=b.z;pred=b.predict(state,z);np.testing.assert_array_equal(pred,U['predict'](z,'ledger',src.teacher_bank,src.bank['ledger']));coords+=pred.size;heads+=len(state.bank)
        for x in (b,t):
            if x is None:continue
            try:x.fit();raise AssertionError('training unlocked')
            except PermissionError:blocked+=1
        teachers+=0 if t is None else len(state.teacher.bank)
        for role,name in ((0,'loss'),(1,'profit')):
            for th in (0,10,25,50,100):
                j=U['select'](z,pred,{name:th},role);rr=U['requests'](z,j)
                for lat in LAT:
                    a=U['score'](prior.q,prior.gap,z,rr,cal,lat);row=rows.setdefault((name,th,lat),{k:0 for k in a})
                    for k,v in a.items():row[k]+=v
    checks=0;arch=pd.read_csv(D/f'cal_{src.month}.csv');arch=arch[arch['mode']=='ledger']
    for _,r in arch.iterrows():
        sc=[rows[r['role'],r['threshold'],lat] for lat in LAT];assert min(a['delta_cents'] for a in sc)==r['worst_delta'] and max(a['lost_known'] for a in sc)==r['lost_known'] and sc[0]['changed']==r['changed'];checks+=1
    gates,gate_rows=calibrate_original(full_z,U['predict'](full_z,'ledger',src.teacher_bank,src.bank['ledger']),full_z['t']>=split,prior)
    assert gates==src.gates['ledger']
    return dict(source_gates=gates,source_gate_rows=len(gate_rows),source_month=src.month,source_heads=heads,teacher_heads=teachers,blocked_source_fits=blocked,source_calibration_rows=checks,source_forecast_coordinates=coords)

def verify_native_folds(rec):
    m=rec.source.month;plans=teachers=blocked=unavailable=0
    for key in rec.histories:
        for peer in (False,True):
            if peer and key[2]<0:continue
            fold=native_fold(rec,key,peer,m+1)
            if fold is None:continue
            b,cal=fold;assert not (b.mask&cal).any();plans+=1;unavailable+=not b.teacher_available
            if not b.teacher_available:assert not b.jobs
            t=native_teacher(rec,key,peer,m+2);assert t is not None;teachers+=1
            for x in (b,t):
                try:x.fit();raise AssertionError('training unlocked')
                except PermissionError:blocked+=1
    return dict(native_fold_plans=plans,native_teacher_plans=teachers,blocked_native_fold_fits=blocked,missing_native_prior_teacher_plans=int(unavailable),complete_native_frontier=False)


def verify_native_score(rec):
    """Score the already-frozen observed requests only; no native calibration/fit."""
    checks=0
    for book in range(3):
        for side in (0,1):
            ps=[p for p in rec.cache.values() if p is not None and (p['book'],p['side'])==(book,side)]
            if not ps:continue
            z=signed_inputs({k:np.concatenate([p['native_inputs'][k] for p in ps]) for k in ps[0]['native_inputs']},book);choice=np.array([p['choice'] for p in ps],'i2');rr=U['requests'](z,choice);mask=np.ones(len(ps),bool)
            for li,lat in enumerate(LAT):
                sc=native_score(z,choice,mask,lat);v=[];known=[]
                for p in ps:
                    cash=p['event_grade'][li];ok=p['event_grade_known'][li];v.append(int(cash)*(-1 if book==2 else 1));known.append(bool(ok))
                v=np.array(v,'i8');k=np.array(known,bool);ref=z['ref'][:,li];rk=z['rk'][:,li];common=k&rk
                assert sc['known']==int(k.sum()) and sc['net_cents']==int(v[k].sum()) and sc['delta_cents']==int((v[common]-ref[common]).sum()) and sc['changed']==int((rr!=z['r']).sum())
                checks+=4
    return checks
