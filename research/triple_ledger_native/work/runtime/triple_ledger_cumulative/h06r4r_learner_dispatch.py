"""4R callable/state/consumer connection, additive to the protected 4X lineage.

No training in ordinary replay. Original functions are compiled from the pinned
4R source; all native targets are supplied by the existing native receiver.
Historical source reference weights never become native trained state.
"""
from dataclasses import dataclass
import ast
from types import SimpleNamespace, MappingProxyType
from inspect import signature
import numpy as np
from h06r4r_pretraining import R4, R, MODES, ROLES, CONFIGS, LAT, EconomicSource, hazard_targets
from h06r4c_pretraining import original_defs, ro, sha
from h06r4q_pretraining import NA, RaceSource

# Reuse original function bodies, not another ridge implementation. The guarded
# public dispatch is the only new code path that can invoke these fit functions.
_ORIGINAL = original_defs(R4/'run.py', ('ridge','hazards','fit','pred','hazardpred','feats','policy','decide'), (),
                          dict(np=np, q4=SimpleNamespace(NA=NA), INF=2**30))
WIDTH = {'hazard':28, 'economic':28, 'race':82, 'ledger_race':136, 'trace_race':152}
# Derive/verify original widths from the actual frozen source design: 12 + 8 + 8.
assert R['design'](np.zeros((1,12),'f4')).shape[1] == WIDTH['hazard']

def freeze_bank(bank):
    return MappingProxyType({name:MappingProxyType({g:ro(w) for g,w in co.items()}) for name,co in bank.items()})

_src_tree=ast.parse((R4/'run.py').read_text())
_main=next(x for x in _src_tree.body if isinstance(x,ast.FunctionDef) and x.name=='main')
_calibration_loop=next(x for node in _main.body if isinstance(node,ast.If) for x in node.body
                       if isinstance(x,ast.For) and isinstance(x.iter,ast.Name) and x.iter.id=='MODES')
_SOURCE_CALIBRATION=compile(ast.Module(body=[_calibration_loop],type_ignores=[]),str(R4/'run.py'),'exec')
_ORIGINAL.update(MODES=MODES,ROLES=ROLES,LAT=LAT,score=R['score'])

@dataclass(frozen=True)
class Identity:
    recipient: tuple
    domain: str
    origin: str
    mode: str
    group: int
    month: int
    frontier: int

@dataclass(frozen=True)
class RidgeState:
    identity: Identity
    weights: np.ndarray

@dataclass(frozen=True)
class RidgeBinding:
    identity: Identity
    x: np.ndarray
    y: np.ndarray
    enabled: bool
    ridge_diagonal: float

    @classmethod
    def from_job(cls, identity, job):
        x,y=job['x'],job['y']; mode=identity.mode
        if x.ndim!=2 or x.shape[1]!=WIDTH[mode] or len(x)!=len(y):
            raise ValueError('4R original matrix shape')
        if y.shape != ((len(x),54) if mode=='hazard' else (len(x),)):
            raise ValueError('4R original target shape')
        if not np.isfinite(x).all() or not np.isfinite(y).all():
            raise ValueError('4R nonfinite matrix/target')
        if x.flags.writeable or y.flags.writeable:
            raise ValueError('4R immutable input required')
        if job['enabled'] != (len(y)>=80) or job['ridge_diagonal']!=max(10,len(y)*.004):
            raise ValueError('4R original support/regularization')
        signature(_ORIGINAL['ridge']).bind(x,y)
        return cls(identity,x,y,job['enabled'],job['ridge_diagonal'])

    def fit(self, *, training_authorized=False):
        if training_authorized is not True:
            raise PermissionError('Triple Ledger training is not authorized')
        if self.identity.domain=='native':
            raise ValueError('native 4R fitting must use the original chronological two-stage fold')
        if not self.enabled:
            return None # original absent-head fallback; never invent coefficients
        return RidgeState(self.identity,ro(_ORIGINAL['ridge'](self.x,self.y)))

    def predict(self,state,x):
        if not isinstance(state,RidgeState) or state.identity != self.identity:
            raise ValueError('4R state/recipient identity mismatch')
        if x.ndim!=2 or x.shape[1]!=self.x.shape[1] or not np.isfinite(x).all():
            raise ValueError('4R inference matrix')
        shape=(self.x.shape[1]+1,54) if self.identity.mode=='hazard' else (self.x.shape[1]+1,)
        if state.weights.shape!=shape or state.weights.flags.writeable:
            raise ValueError('4R immutable coefficient shape')
        return _ORIGINAL['pred'](x,state.weights)

class OriginalSourceFold:
    """Original two-stage source fold; distinct from independent native states."""
    def __init__(self,source,prior):
        if source.month != prior.month+1:raise ValueError('4R original prior-month chronology')
        self.source=source;self.prior=prior
        self.z,_=prior.sample(CONFIGS[0]);self.src,_=prior.sample('source')
        days=np.unique(self.z['t']//86400000)
        self.a=int(days[int(.35*len(days))]*86400000)
        self.b=int(days[int(.65*len(days))]*86400000)
        self.hazard_mask=self.z['t']+32000<self.a
        self.source_mask=self.src['t']+32000<self.a
        self.fit_mask=(self.z['t']>=self.a)&(self.z['t']+32000<self.b)
        self.calibration_mask=self.z['t']>=self.b
        ap,sp=source.forecasts(self.z)
        signature(_ORIGINAL['hazards']).bind(self.z,self.hazard_mask)
        signature(_ORIGINAL['hazards']).bind(self.src,self.source_mask)
        for mode in MODES:signature(_ORIGINAL['fit']).bind(self.z,mode,ap,sp,self.fit_mask)

    def fit(self, *, training_authorized=False):
        if training_authorized is not True:
            raise PermissionError('Triple Ledger training is not authorized')
        ah=_ORIGINAL['hazards'](self.z,self.hazard_mask)
        sh=_ORIGINAL['hazards'](self.src,self.source_mask)
        ap=_ORIGINAL['hazardpred'](self.z,ah);sp=_ORIGINAL['hazardpred'](self.z,sh)
        # Run the exact original fit + calibration selection loop from main,
        # not a replacement threshold optimizer. Never called in pretraining.
        co={};gates={};cal=[]
        local=dict(z=self.z,ap=ap,sp=sp,fitmask=self.fit_mask,cm=self.calibration_mask,
                   pq=self.prior.q,pg=self.prior.gap,m=self.source.month,co=co,gates=gates,cal=cal)
        env=dict(_ORIGINAL,**local)
        exec(_SOURCE_CALIBRATION,env,env)
        return freeze_bank({'actual_h':ah,'source_h':sh,**co}),MappingProxyType(gates),tuple(cal)

class NativeDispatch:
    def __init__(self,receiver):
        self.receiver=receiver
        self.source=receiver.source
        self.original_sha256=sha(R4/'run.py')

    def native_bindings(self,key,cutoff,peer=False):
        for j in self.receiver.learner_arguments(key,cutoff,peer):
            group=j['group'];teacher=key[2:4] if peer else key[:2]
            if tuple(j['recipient'])!=key or group//3!=teacher[1]:raise ValueError('4R wrong teacher side')
            ident=Identity(key,'native','peer' if peer else 'own',j['mode'],group,self.source.month,cutoff)
            yield RidgeBinding.from_job(ident,j)

    def source_bindings(self,key,prior):
        for j in self.receiver.source_learner_arguments(key,prior):
            if not j['reference_only'] or tuple(j['recipient'])!=key:raise ValueError('4R reference domain')
            ident=Identity(key,'source_reference',j.get('origin','policy'),j['mode'],j['group'],prior.month,j['split'])
            yield RidgeBinding.from_job(ident,j)

    def reference_packet(self,packet):
        """Run the original inference and request consumers from recovered bank.
        Inputs belong to the packet; source weights remain source-reference only.
        This is not a trade or a newly learned native prediction.
        """
        race=packet['race'];f=int(race['evidence'][1]);event=packet['event'];n=len(event)
        z=dict(i=np.zeros(n,'i4'),g=packet['group'],basis=packet['basis'],trace=packet['trace'],
               r=np.array([race['boundary']-f],'i4'),off=(event-f).astype('i4'))
        bank=self.source.bank
        ap=_ORIGINAL['hazardpred'](z,bank.get('actual_h',{}))
        sp=_ORIGINAL['hazardpred'](z,bank.get('source_h',{}))
        # January fallback supplies neither trained scores nor requests.
        out={}
        for mode in packet['features']:
            x=_ORIGINAL['feats'](z,mode,ap,sp)
            if self.source.month==1:out[mode]=(x,None,None);continue
            scores=_ORIGINAL['policy'](z,mode,ap,sp,bank.get(mode,{}))
            req={role:_ORIGINAL['decide'](z,scores,self.source.gates[mode+'_'+role],role) for role in ROLES}
            req.update({role+'_shadow':_ORIGINAL['decide'](z,scores,0,role) for role in ROLES})
            a,b,r=req['profit'],req['loss'],z['r'];req['combined']=np.where(a==r,b,np.where(b==r,a,np.minimum(a,b)))
            out[mode]=(x,scores,req)
        return ap,sp,out

    def consume_native(self,key,cutoff,peer=False,bank=None):
        """Mature native receipt consumer. An absent learned state stays absent.
        After explicit training, only the same lane/side and period's bank is
        accepted. This advisory result cannot modify the order engine.
        """
        origin='peer' if peer else 'own'
        if bank is not None and (not isinstance(bank,NativeBank) or bank.recipient!=key or bank.origin!=origin or bank.decision_month!=self.source.month):
            raise ValueError('4R native consumer state provenance')
        for identity,a,b,ready in self.receiver.read(key,cutoff):
            p=b if peer else a
            if p is None:continue
            yield dict(identity=identity,recipient=key,origin=origin,ready=ready,
                       teacher=(p['book'],p['side']),native_state_available=bank is not None,
                       inference=None if bank is None else bank.infer(p,key,origin,self.source),
                       authority_changed=False)

    def capture(self,cutoff,prior=None):
        """Ordinary consumer: verify executable native learner bindings and
        independently consume the original frozen source policy. No fit calls.
        Preserve identity on all 30 native recipient lanes, including peer side.
        """
        native={};reference={};packets={};witness=0;requests=0;hazards=0
        for key in self.receiver.histories:
            for peer in (False,True):
                for job in self.native_bindings(key,cutoff,peer):
                    if job.identity in native:raise ValueError('duplicate native head')
                    native[job.identity]=job
            if prior is not None:
                for job in self.source_bindings(key,prior):
                    if job.identity in reference:raise ValueError('duplicate reference head')
                    reference[job.identity]=job
            for _,a,b,ready in self.receiver.read(key,cutoff):
                if ready>=cutoff:raise ValueError('immature 4R packet')
                for p in (a,b):
                    if p is None:continue
                    # Consume each unique book/side path once, preserving every
                    # delivery separately in the lane binding registry.
                    ident=(int(p['race']['evidence'][0]),p['book'],p['side'])
                    if ident in packets:continue
                    ap,sp,values=self.reference_packet(p);packets[ident]=p
                    np.testing.assert_array_equal(ap,p['actual_hazard']);np.testing.assert_array_equal(sp,p['source_hazard']);hazards+=ap.size+sp.size
                    for mode,(x,scores,req) in values.items():
                        np.testing.assert_array_equal(x,p['features'][mode]);witness+=x.size
                        if scores is not None:
                            np.testing.assert_array_equal(scores,p['frozen_scores'][mode])
                            for name,v in req.items():np.testing.assert_array_equal(v,p['reference_requests'][mode][name]);requests+=v.size
        self.native=MappingProxyType(native);self.reference=MappingProxyType(reference)
        return dict(native_bound=len(native),native_supported=sum(x.enabled for x in native.values()),
                    source_bound=len(reference),source_supported=sum(x.enabled for x in reference.values()),
                    unique_native_paths=len(packets),feature_coordinates=witness,hazard_coordinates=hazards,
                    frozen_request_checks=requests,lanes=len(self.receiver.histories),original_sha256=self.original_sha256,
                    fit_called=False,authority_changed=False)

@dataclass(frozen=True)
class NativeBank:
    """Only produced by an authorized chronological native fold, not a source bank."""
    recipient: tuple
    origin: str
    decision_month: int
    models: object

    def infer(self,packet,recipient,origin,source):
        if recipient!=self.recipient or origin!=self.origin or source.month!=self.decision_month:
            raise ValueError('native learned bank belongs to another recipient/period')
        teacher=recipient[2:4] if origin=='peer' else recipient[:2]
        if (packet['book'],packet['side'])!=teacher:raise ValueError('native learned bank wrong book/side')
        race=packet['race'];f=int(race['evidence'][1]);event=packet['event'];n=len(event)
        z=dict(i=np.zeros(n,'i4'),g=packet['group'],basis=packet['basis'],trace=packet['trace'],
               r=np.array([race['boundary']-f],'i4'),off=(event-f).astype('i4'))
        ap=_ORIGINAL['hazardpred'](z,self.models['native_h'])
        sp=_ORIGINAL['hazardpred'](z,source.bank.get('source_h',{}))
        result={}
        for mode in packet['features']:
            co=self.models[mode];supported=np.isin(z['g'],list(co))
            score=_ORIGINAL['policy'](z,mode,ap,sp,co)
            # New native bank is advisory. Original frozen decision authority
            # remains separate; calibration/promotion needs owner approval.
            result[mode]=MappingProxyType(dict(scores=ro(score),supported=ro(supported),
                request=ro(_ORIGINAL['decide'](z,score,None,'profit'))))
        return MappingProxyType(dict(recipient=recipient,origin=origin,teacher=teacher,
                native_hazard=ro(ap),source_reference_hazard=ro(sp),modes=MappingProxyType(result),
                authority_changed=False))

class NativeFold:
    """Independent recipient/teacher 4R earlier-month hazard -> economics.

    Use the original calendar splits and 32 s embargo, plus native witnessed
    label maturity. Never use future or another book's outcomes. Frozen
    source_h remains the original source-anchor teacher (not a native peer).
    A short fixture may validate the binding but is not a complete fit fold.
    """
    def __init__(self,dispatch,next_source):
        self.dispatch=dispatch;self.receiver=dispatch.receiver;self.prior=dispatch.source;self.next=next_source
        if next_source.month!=self.prior.month+1:raise ValueError('4R native prior month only')
        src,_=self.prior.sample(CONFIGS[0]);days=np.unique(src['t']//86400000)
        self.a=int(days[int(.35*len(days))]*86400000);self.b=int(days[int(.65*len(days))]*86400000)
        self.complete_frontier=self.receiver.cutoff==len(self.prior.q)-1

    def assemble(self,key,peer=False,trace_only=False):
        teacher=key[2:4] if peer else key[:2]
        rows=[(p,ready) for _,a,b,ready in self.receiver.read(key,self.receiver.cutoff)
              for p in [b if peer else a] if p is not None and (not trace_only or p['trace'] is not None)]
        if not rows:return None
        rows.sort(key=lambda pr:(int(pr[0]['race']['evidence'][1]),pr[1]))
        ps=[p for p,_ in rows];q=self.prior.q;f=np.array([p['race']['evidence'][1] for p in ps],'i4')
        ready=np.array([r for _,r in rows],'i4');assert np.all(ready<self.receiver.cutoff)
        if any((p['book'],p['side'])!=teacher for p in ps):raise ValueError('4R mixed native teacher')
        def cat(name):return np.concatenate([p[name] for p in ps],axis=0)
        x=np.concatenate([p['race']['features'] for p in ps]);y=np.concatenate([p['race']['labels'] for p in ps])
        n=[len(p['event']) for p in ps];i=np.repeat(np.arange(len(ps),dtype='i4'),n)
        sign=-1 if teacher[0]==2 else 1
        delta=np.concatenate([np.min(sign*(p['alternative_signed_cash']-p['baseline_signed_cash']),axis=1).clip(-1500,1500).astype('f4') for p in ps])
        damage=np.concatenate([np.any((sign*p['baseline_signed_cash']>0)&(sign*p['alternative_signed_cash']<=0),axis=1) for p in ps])
        z=dict(i=i,f=f,t=q['t'][f],ready_ms=q['t'][ready],x=x,y=y,g=cat('group'),basis=cat('basis'),
               known=cat('known'),delta=delta,damage=damage,trace=cat('trace') if trace_only else None)
        # Exact label parity with the existing native contracts, including the
        # loss book sign. No alternative source targets are generated.
        np.testing.assert_array_equal(hazard_targets(z),cat('hazard_target'))
        target=z['delta']-(np.where(z['g']%3==2,15,75))*z['damage']
        np.testing.assert_array_equal(target,np.concatenate([p['economic_targets']['economic'] for p in ps]))
        hmask=(z['t']+32000<self.a)&(z['ready_ms']<self.a)
        emask=(z['t']>=self.a)&(z['t']+32000<self.b)&(z['ready_ms']<self.b)
        cmask=z['t']>=self.b
        assert not (hmask&emask).any() and not (emask&cmask).any()
        return z,hmask,emask,cmask

    def plan(self,key,peer=False):
        full=self.assemble(key,peer)
        if full is None:return None
        z,hm,em,cm=full;signature(_ORIGINAL['hazards']).bind(z,hm)
        # Bind the original economic callable with real frozen-reference arrays
        # only to check actual argument shapes; not a newly trained native forecast.
        for mode in MODES:
            data=self.assemble(key,peer,True) if mode=='trace_race' else full
            if data is None:continue
            d,_,m,_=data
            ap=_ORIGINAL['hazardpred'](d,self.next.bank.get('actual_h',{}));sp=_ORIGINAL['hazardpred'](d,self.next.bank.get('source_h',{}))
            signature(_ORIGINAL['fit']).bind(d,mode,ap,sp,m)
            assert _ORIGINAL['feats'](d,mode,ap,sp).shape==(len(d['i']),WIDTH[mode])
        return dict(recipient=key,peer=peer,paths=len(z['f']),events=len(z['i']),hazard_paths=int(hm.sum()),
                    economic_paths=int(em.sum()),calibration_paths=int(cm.sum()),complete_frontier=self.complete_frontier)

    def fit(self,key,peer=False,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training is not authorized')
        if not self.complete_frontier:raise ValueError('incomplete earlier-month native fold')
        full=self.assemble(key,peer)
        if full is None:return None
        z,hm,_,_=full;ah=_ORIGINAL['hazards'](z,hm)
        bank={'native_h':ah}
        for mode in MODES:
            data=self.assemble(key,peer,True) if mode=='trace_race' else full
            if data is None:bank[mode]={};continue
            d,_,em,_=data
            ap=_ORIGINAL['hazardpred'](d,ah);sp=_ORIGINAL['hazardpred'](d,self.next.bank.get('source_h',{}))
            bank[mode]=_ORIGINAL['fit'](d,mode,ap,sp,em)
        return NativeBank(key,'peer' if peer else 'own',self.next.month,freeze_bank(bank))
