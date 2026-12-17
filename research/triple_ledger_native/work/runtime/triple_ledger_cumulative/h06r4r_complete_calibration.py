"""Original 4R native chronological calibration and dual-role consumer.
Additive repair: original source remains immutable; pretraining never fits.
Native calibration is advisory; signed native virtual extrema are not orders.
"""
import ast
from dataclasses import dataclass
from inspect import signature
from types import MappingProxyType, SimpleNamespace
import numpy as np
from h06r4r_learner_dispatch import (NativeFold, NativeBank, NativeDispatch,
    _ORIGINAL, R4, MODES, ROLES, LAT, freeze_bank, ro, EconomicSource, RaceSource)
from h06r4c_pretraining import H, D, original_defs

# Extract exact original score reducer and role/threshold calibration loop.
_main=next(x for x in ast.parse((R4/'run.py').read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='main')
_loop=next(x for x in ast.walk(_main) if isinstance(x,ast.For) and isinstance(x.iter,ast.Name) and x.iter.id=='ROLES' and any(isinstance(y,ast.Name) and y.id=='best' for y in ast.walk(x)))
_ROLE_CALIBRATION=compile(ast.Module(body=[_loop],type_ignores=[]),str(R4/'run.py'),'exec')
_SOURCE_SCORE_PATH=next(D.glob('*CYCLE4F*'))/'run.py'

def original_requests(z,score,gates,mode):
    r=z['r']; req={role:ro(_ORIGINAL['decide'](z,score,gates[mode+'_'+role],role)) for role in ROLES}
    req.update({role+'_shadow':ro(_ORIGINAL['decide'](z,score,0,role)) for role in ROLES})
    a,b=req['profit'],req['loss'];req['combined']=ro(np.where(a==r,b,np.where(b==r,a,np.minimum(a,b))))
    return MappingProxyType(req)

class NativeCalibration:
    """Transport the original score reducer to the existing native objective.
    Actual baseline uses the original latency grade; virtual baseline is its
    witnessed extremum, not a made-up order at the extremum plus one quote.
    The existing native loss objective reverses signed cash. No new thresholds.
    """
    def __init__(self,q,gap,z,book):
        self.q=q;self.gap=gap;self.z=z;self.book=int(book)
        self.sign=-1 if book==2 else 1
        self.reducer=original_defs(_SOURCE_SCORE_PATH,('score',),(),dict(np=np,h=SimpleNamespace(grade=self.grade)))['score']
    def grade(self,q,gap,f,s,r,lat):
        if q is not self.q or gap is not self.gap or not np.array_equal(f,self.z['f']) or not np.array_equal(s,self.z['s']):raise ValueError('4R calibration provenance mismatch')
        v,k,e=H['grade'](q,gap,f,s,r,lat)
        if self.book!=0:
            same=r==self.z['r'];v=np.where(same,self.z['observed_cash'],v);k=np.where(same,True,k);e=np.where(same,self.z['exit'],e)
        return self.sign*v,k,e
    def score(self,q,gap,z,req,mask,lat):
        if z is not self.z:raise ValueError('4R calibration dataset mismatch')
        return self.reducer(q,gap,z['f'],z['s'],z['r'],req,mask,lat)

@dataclass(frozen=True)
class CompleteNativeBank(NativeBank):
    gates: object
    calibration: tuple
    def infer(self,packet,recipient,origin,source):
        if recipient!=self.recipient or origin!=self.origin or source.month!=self.decision_month:raise ValueError('4R native bank provenance')
        teacher=recipient[2:4] if origin=='peer' else recipient[:2]
        if (packet['book'],packet['side'])!=teacher:raise ValueError('4R native bank teacher mismatch')
        race=packet['race'];f=int(race['evidence'][1]);event=packet['event'];n=len(event)
        z=dict(i=np.zeros(n,'i4'),g=packet['group'],basis=packet['basis'],trace=packet['trace'],r=np.array([race['boundary']-f],'i4'),off=(event-f).astype('i4'))
        ap=_ORIGINAL['hazardpred'](z,self.models['native_h']);sp=_ORIGINAL['hazardpred'](z,source.bank.get('source_h',{}));out={}
        for mode in packet['features']:
            co=self.models[mode];score=_ORIGINAL['policy'](z,mode,ap,sp,co)
            out[mode]=MappingProxyType(dict(scores=ro(score),supported=ro(np.isin(z['g'],list(co))),requests=original_requests(z,score,self.gates,mode)))
        return MappingProxyType(dict(recipient=recipient,origin=origin,teacher=teacher,native_hazard=ro(ap),source_reference_hazard=ro(sp),modes=MappingProxyType(out),authority_changed=False))

class CompleteNativeFold(NativeFold):
    def __init__(self,dispatch,next_source,*,full_population_verified=False):
        super().__init__(dispatch,next_source)
        # Complete quote coverage alone is insufficient: a bounded offer sample
        # is not the authorized complete native earlier-month population.
        self.complete_frontier=self.complete_frontier and full_population_verified is True
    def assemble(self,key,peer=False,trace_only=False):
        out=super().assemble(key,peer,trace_only)
        if out is None:return None
        z,hm,em,cm=out
        rows=[(p,ready) for _,a,b,ready in self.receiver.read(key,self.receiver.cutoff) for p in [b if peer else a] if p is not None and (not trace_only or p['trace'] is not None)]
        rows.sort(key=lambda pr:(int(pr[0]['race']['evidence'][1]),pr[1]));ps=[p for p,_ in rows];f=z['f']
        z.update(s=np.array([p['side'] for p in ps],'i1'),r=np.array([p['race']['boundary'] for p in ps],'i4')-f,exit=np.array([p['race']['exit'] for p in ps],'i4'),observed_cash=np.array([p['race']['signed_cash'] for p in ps],'i8'),off=np.concatenate([p['event']-int(p['race']['evidence'][1]) for p in ps]).astype('i4'))
        assert len(z['off'])==len(z['i']) and np.all(z['off']<z['r'][z['i']]) and np.all(z['exit']<self.receiver.cutoff)
        return z,hm,em,cm
    def calibration_contract(self,key,peer=False,trace_only=False):
        result=self.assemble(key,peer,trace_only)
        if result is None:return None
        z,hm,em,cm=result;teacher=key[2:4] if peer else key[:2];q=self.prior.q[:self.receiver.cutoff];gap=self.prior.gap[:self.receiver.cutoff]
        score=NativeCalibration(q,gap,z,teacher[0]);signature(score.score).bind(q,gap,z,z['r'],cm,0)
        return z,hm,em,cm,score
    def fit(self,key,peer=False,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training is not authorized')
        if not self.complete_frontier:raise ValueError('incomplete earlier-month native fold')
        full=self.calibration_contract(key,peer)
        if full is None:return None
        z,hm,_,_,_=full;ah=_ORIGINAL['hazards'](z,hm);bank={'native_h':ah};gates={};cal=[]
        for mode in MODES:
            data=self.calibration_contract(key,peer,True) if mode=='trace_race' else full
            if data is None:
                bank[mode]={};gates.update({mode+'_'+role:None for role in ROLES});continue
            d,_,em,cm,score=data;ap=_ORIGINAL['hazardpred'](d,ah);sp=_ORIGINAL['hazardpred'](d,self.next.bank.get('source_h',{}));bank[mode]=_ORIGINAL['fit'](d,mode,ap,sp,em);p=_ORIGINAL['policy'](d,mode,ap,sp,bank[mode])
            env=dict(_ORIGINAL,mode=mode,z=d,p=p,cm=cm,pq=score.q,pg=score.gap,m=self.next.month,score=score.score,gates=gates,cal=cal)
            exec(_ROLE_CALIBRATION,env,env)
        return CompleteNativeBank(key,'peer' if peer else 'own',self.next.month,freeze_bank(bank),MappingProxyType(gates),tuple(MappingProxyType(row) for row in cal))

class CompleteDispatch(NativeDispatch):
    def fold(self,next_source,*,full_population_verified=False):return CompleteNativeFold(self,next_source,full_population_verified=full_population_verified)
    def consume_native(self,key,cutoff,peer=False,bank=None):
        if bank is not None and not isinstance(bank,CompleteNativeBank):raise ValueError('4R incomplete native calibration bank rejected')
        return super().consume_native(key,cutoff,peer,bank)
