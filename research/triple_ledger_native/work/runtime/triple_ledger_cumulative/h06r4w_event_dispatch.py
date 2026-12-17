"""Original memory learner callable; independent identity and frozen-state contract.
Connection-only: no fit or calibration authorized in the current research stage.
"""
from h06r4v_event_connection import (FitIdentity,TeacherIdentity,TeacherState,TeacherBinding,ORIGINAL,U,K,ro,signed_inputs,frozen_bank,fit_arguments,calibrate_original)
from dataclasses import dataclass,replace
from types import MappingProxyType
from inspect import signature
import numpy as np

@dataclass(frozen=True)
class MemoryState:
    identity:FitIdentity
    teacher:TeacherState
    bank:object
    gates:object=None

class MemoryBinding:
    def __init__(self,identity,z,mask,teacher,prior_month=None,complete=False,calibration_mask=None):
        self.identity=identity;self.prior_month=prior_month;self.complete=bool(complete);self.z=signed_inputs(z,identity.teacher[0]);self.mask=ro(np.asarray(mask,bool).copy());self.teacher=teacher;self.calibration_mask=None if calibration_mask is None else ro(np.asarray(calibration_mask,bool).copy())
        if identity.mode!='memory' or not np.all(z['s']==identity.teacher[1]) or z['mem'].shape!=(len(z['s']),8):raise ValueError('4W identity or memory mismatch')
        if self.calibration_mask is not None and (self.mask&self.calibration_mask).any():raise ValueError('4W fit/calibration overlap')
        if teacher is not None:
            i=teacher.identity
            if (i.domain,i.recipient,i.origin,i.teacher,i.decision_month,i.source_month)!=(identity.domain,identity.recipient,identity.origin,identity.teacher,identity.month,identity.month-2):raise ValueError('4W incorrect prior teacher identity')
        self.teacher_available=teacher is not None or identity.month<=2;tc={} if teacher is None else teacher.bank
        signature(ORIGINAL['fit']).bind(self.z,'memory',tc,self.mask);signature(U['predict']).bind(self.z,'memory',tc,{})
        self.jobs=tuple(j for j in fit_arguments(z,'memory',tc,self.mask,sign=-1 if identity.teacher[0]==2 else 1) if j['group']//2==identity.teacher[1]) if self.teacher_available else ()
        for j in self.jobs:
            assert j['x'].shape[1]==66 and j['known_x'].shape[1]==66
            signature(ORIGINAL['ridge']).bind(j['x'],j['y']);signature(ORIGINAL['ridge']).bind(j['known_x'],j['known_y'])
    def fit(self,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
        if not self.complete or self.prior_month!=self.identity.month-1 or not self.teacher_available:raise ValueError('4W complete earlier-month fold and matching teacher required')
        tc={} if self.teacher is None else self.teacher.bank
        return MemoryState(self.identity,self.teacher,frozen_bank({k:ro(v) for k,v in ORIGINAL['fit'](self.z,'memory',tc,self.mask).items()},(67,2),self.identity.teacher[1]))
    def predict(self,state,z):
        if not self.teacher_available or not isinstance(state,MemoryState) or state.identity!=self.identity or state.teacher is not self.teacher:raise ValueError('4W prior state mismatch')
        return U['predict'](z,'memory',{} if state.teacher is None else state.teacher.bank,state.bank)
    def calibrate(self,state,prior,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
        if self.identity.domain!='native' or not self.complete or not self.teacher_available or self.calibration_mask is None or prior.month!=self.prior_month:raise ValueError('4W complete native calibration fold required')
        gates,rows=calibrate_original(self.z,self.predict(state,self.z),self.calibration_mask,prior,True)
        return replace(state,gates=MappingProxyType(gates)),rows

def connect_observed_bindings(rec):
    """Connect matured event-derived observed targets, not reference-policy state.
    Bounded diagnostic cannot authorize fitting a chronological native fold.
    """
    rec.fit_bindings={};blocked=0
    for key in rec.histories:
        for peer in (False,True):
            rows=[b if peer else a for _,a,b,_ in rec.read(key,rec.cutoff)];rows=[p for p in rows if p is not None]
            if not rows:continue
            assert all(p['observation_provenance']=='native_memory_event' for p in rows)
            t=key[2:] if peer else key[:2];z={k:np.concatenate([p['native_inputs'][k] for p in rows]) for k in rows[0]['native_inputs']}
            i=FitIdentity('native',key,'peer' if peer else 'own',t,'memory',rec.source.month,rec.cutoff)
            b=MemoryBinding(i,z,np.ones(len(z['f']),bool),None);rec.fit_bindings[i]=b
            try:b.fit();raise AssertionError('training unlocked')
            except PermissionError:blocked+=1
    return dict(observed_fit_bindings=len(rec.fit_bindings),blocked_fits=blocked,missing_older_teacher_bindings=sum(not b.teacher_available for b in rec.fit_bindings.values()))
