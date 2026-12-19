"""4V ledger-conditioned native observation and original teacher/learner dispatch.
No model fitting or new order authority. Reference and native state stay separate.
"""
from dataclasses import dataclass, replace
from types import MappingProxyType
from inspect import signature
import numpy as np
from h06r4v_pretraining import LedgerContractSource, NativeLedgerContracts, TraceSource, native_trace_projections
from h06r4u_event_connection import ContractEventConsumer, FitIdentity, FitState, ORIGINAL, U,H,LAT,K,ro,fit_arguments,original_defs,D,CF
from r99_r61_ordinary_consumers import LANES
TEACH=original_defs(D/'run.py',('teach',),(),dict(np=np,base=U['base'],ridge=ORIGINAL['ridge'],K=K))['teach']

def frozen_bank(bank,shape,side):
    for (g,j),w in bank.items():
        if g//2!=side or not 0<=j<K or w.shape!=shape or w.flags.writeable or not np.isfinite(w).all():
            raise ValueError('invalid 4V coefficient or side')
    return MappingProxyType(dict(bank))

def signed_inputs(z,book):
    out={k:ro(np.asarray(v).copy()) for k,v in z.items()}
    if book==2:
        for k in ('v','ref'):out[k]=ro(-out[k])
    return out

@dataclass(frozen=True)
class TeacherIdentity:
    domain:str
    recipient:tuple
    origin:str
    teacher:tuple
    source_month:int
    decision_month:int
    frontier:int
@dataclass(frozen=True)
class TeacherState:
    identity:TeacherIdentity
    bank:object
@dataclass(frozen=True)
class LedgerState:
    identity:FitIdentity
    teacher:TeacherState
    bank:object
    gates:object=None

class TeacherBinding:
    """Exact original teach() using its distinct 33-coordinate basis and targets."""
    def __init__(self,identity,z,complete):
        self.identity=identity;self.complete=bool(complete);book,side=identity.teacher
        if identity.source_month+2!=identity.decision_month or not np.all(z['s']==side):raise ValueError('4V teacher chronology/side')
        self.z=signed_inputs(z,book);signature(TEACH).bind(self.z);x=U['base'](self.z);self.jobs=[]
        for g in (2*side,2*side+1):
            for j in range(K):
                ii=(self.z['o']>0)&(self.z['s']*2+self.z['role']==g)&self.z['k'][:,0,j]&self.z['k'][:,0,0]
                y=np.clip(self.z['v'][ii,0,j]-self.z['v'][ii,0,0],-1000,1000).astype('f4')/100.
                self.jobs.append(dict(group=g,action=j,x=ro(x[ii]),y=ro(y),enabled=int(ii.sum())>60));signature(ORIGINAL['ridge']).bind(x[ii],y)
        self.jobs=tuple(self.jobs)
    def fit(self,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
        if not self.complete:raise ValueError('complete original teacher population required')
        return TeacherState(self.identity,frozen_bank({k:ro(v) for k,v in TEACH(self.z).items()},(34,),self.identity.teacher[1]))

class LedgerBinding:
    def __init__(self,identity,z,mask,teacher,prior_month=None,complete=False,calibration_mask=None):
        self.identity=identity;self.prior_month=prior_month;self.complete=bool(complete);self.z=signed_inputs(z,identity.teacher[0]);self.mask=ro(np.asarray(mask,bool).copy());self.teacher=teacher;self.calibration_mask=None if calibration_mask is None else ro(np.asarray(calibration_mask,bool).copy())
        if self.calibration_mask is not None and (self.mask&self.calibration_mask).any():raise ValueError('4V fit/calibration overlap')
        if not np.all(z['s']==identity.teacher[1]):raise ValueError('4V side mismatch')
        if teacher is not None:
            i=teacher.identity
            if (i.domain,i.recipient,i.origin,i.teacher,i.decision_month)!=(identity.domain,identity.recipient,identity.origin,identity.teacher,identity.month):raise ValueError('4V wrong teacher identity')
            if i.source_month!=identity.month-2:raise ValueError('4V wrong teacher month')
        tc={} if teacher is None else teacher.bank
        signature(ORIGINAL['fit']).bind(self.z,'ledger',tc,self.mask)
        signature(U['predict']).bind(self.z,'ledger',tc,{})
        # Missing native teachers are not replaced with reference coefficients.
        self.teacher_available=teacher is not None or identity.month<=2
        self.jobs=tuple(j for j in fit_arguments(z,'ledger',tc,self.mask,sign=-1 if identity.teacher[0]==2 else 1) if j['group']//2==identity.teacher[1]) if self.teacher_available else ()
        for job in self.jobs:
            assert job['x'].shape[1]==58 and job['known_x'].shape[1]==58
            signature(ORIGINAL['ridge']).bind(job['x'],job['y']);signature(ORIGINAL['ridge']).bind(job['known_x'],job['known_y'])
    def fit(self,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
        if not self.complete or self.prior_month!=self.identity.month-1 or not self.teacher_available:raise ValueError('complete earlier-month fold and matching teacher required')
        tc={} if self.teacher is None else self.teacher.bank
        return LedgerState(self.identity,self.teacher,frozen_bank({k:ro(v) for k,v in ORIGINAL['fit'](self.z,'ledger',tc,self.mask).items()},(59,2),self.identity.teacher[1]))
    def predict(self,state,z):
        if not self.teacher_available:raise ValueError('4V required older native teacher unavailable')
        if not isinstance(state,LedgerState) or state.identity!=self.identity:raise ValueError('4V state mismatch')
        if state.teacher is not self.teacher:raise ValueError('4V teacher state mismatch')
        return U['predict'](z,'ledger',{} if state.teacher is None else state.teacher.bank,state.bank)
    def calibrate(self,state,prior,*,training_authorized=False):
        # The original threshold calibration is an authorized training-stage
        # operation. Never enable it for bounded or missing-teacher native folds.
        if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
        if self.identity.domain!='native':raise ValueError('4V original source calibration is aggregate across both sides')
        if not self.complete or not self.teacher_available or self.calibration_mask is None or prior.month!=self.prior_month:raise ValueError('4V complete original calibration fold required')
        pred=self.predict(state,self.z);gates,rows=calibrate_original(self.z,pred,self.calibration_mask,prior,self.identity.domain=='native')
        return replace(state,gates=MappingProxyType(gates)),rows

def native_score(z,choice,mask,lat):
    """Run original economic score arithmetic with own-book signed outcomes.
    The two grade calls use the original latency action arrays and the distinct
    native reference endpoint; they do not turn virtual endpoints into orders.
    """
    from types import SimpleNamespace
    from h06r4u_pretraining import DEP
    li=LAT.index(lat);rows=np.arange(len(choice));hit=choice>=0;v=z['ref'][:,li].copy();known=z['rk'][:,li].copy()
    # A no-change choice is the same book reference; a changed request is a
    # separately executable hypothetical candidate, not settled account cash.
    rr=U['requests'](z,choice);changed=hit&(rr!=z['r']);v[changed]=z['v'][rows[changed],li,choice[changed]];known[changed]=z['k'][rows[changed],li,choice[changed]]
    grades=iter(((v,known,None),(z['ref'][:,li],z['rk'][:,li],None)))
    score=original_defs(next(DEP.glob('*CYCLE4F*'))/'run.py',('score',),(),dict(np=np,h=SimpleNamespace(grade=lambda *args:next(grades))))['score']
    return score(None,None,z['f'],z['s'],z['r'],rr,mask,lat)

def calibrate_original(z,pred,cal,prior,native=False):
    """Exact original 4V gate loop, using native book outcomes only in native domain."""
    gates={};rows=[]
    for role,name in ((0,'loss'),(1,'profit')):
        best=0;gates[name]=None
        for th in (0,10,25,50,100):
            j=U['select'](z,pred,{name:th},role);rr=U['requests'](z,j)
            sc=[native_score(z,j,cal,l) if native else U['score'](prior.q,prior.gap,z,rr,cal,l) for l in LAT]
            v=min(a['delta_cents'] for a in sc);lost=max(a['lost_known'] for a in sc)
            rows.append(dict(role=name,threshold=th,worst_delta=v,lost_known=lost,changed=sc[0]['changed']))
            if v>best and lost==0 and sc[0]['changed']>=20:best=v;gates[name]=th
    return gates,tuple(rows)

def event_projection(r99,live4t,fill,side,cutoff):
    """R61 uses the actual native fill record, R99 its selected-source reference.
    No source membership claimed for a side projection or unmatched fill.
    """
    assert fill in live4t.records and fill<cutoff
    a=r99.at(fill,side,cutoff);v=live4t.records[fill];r=np.zeros(12,'f4');t=np.zeros(12,'f4')
    if v is not None:
        if getattr(live4t.source,'received_only',False):
            formation,parent=v['formation'],v['parent_side']
        else:
            z=live4t.source.z;k=v['index'];formation,parent=z['formation'][k],z['base'][k]
        r[8]=live4t.source.month>=2;r[9]=formation/3.;r[10]=parent!=side;r[11]=np.tanh(v['margin']);r[3:5]=v['prob'];r[5]=v['score'][0];r[6]=v['score'][3];r[7]=v['predictions'][side,8];r=np.nan_to_num(r,nan=0,posinf=1,neginf=-1)
    if a is not None:
        k=int(np.searchsorted(r99.z['f'],fill));z=r99.z;active=not a['fallback'];t[0]=active;t[1]=a['capacity']/6.;t[2]=a['parent_side']==side
        if active:
            t[3:5]=np.tanh(z['margin'][k,[side,1-side]]);t[5]=np.tanh(z['actual'][k,side,0]/3);t[6]=z['actual'][k,side,1];t[7]=z['virtual'][k,side]
        else:
            if v is None:raise ValueError('R99 fallback without original R61 fill witness')
            t[3:]=r[3:]
        t=np.nan_to_num(t,nan=0,posinf=1,neginf=-1)
    return ro(t if a is not None else r),ro(t) if a is not None else None,ro(r) if v is not None else None

class LedgerEventConsumer(ContractEventConsumer):
    def __init__(self,lib,h,raw,month,cutoff,live4t,r99):
        self.trace=live4t;self.r99=r99;self.ledger_source=LedgerContractSource(raw,month);self.ledger_obs={};self.ledger_res={};self.native_res={};self.ledger_banks={};self.ledger_bank_reads=0
        super().__init__(lib,h,raw,month,cutoff)
    def bind_ledger_bank(self,state):
        if not isinstance(state,LedgerState):raise ValueError('typed 4V native state required')
        i=state.identity;teacher=i.recipient[2:] if i.origin=='peer' else i.recipient[:2]
        if self.obs or i.domain!='native' or i.mode!='ledger' or i.month!=self.source.month or i.recipient not in LANES or i.teacher!=teacher or i.origin not in ('own','peer') or teacher[0]<0:raise ValueError('4V invalid native state')
        if state.teacher is None and i.month>2:raise ValueError('4V missing native older teacher')
        if state.teacher is not None:
            t=state.teacher.identity
            if (t.domain,t.recipient,t.origin,t.teacher,t.decision_month,t.source_month)!=('native',i.recipient,i.origin,teacher,i.month,i.month-2):raise ValueError('4V wrong native teacher')
            frozen_bank(state.teacher.bank,(34,),teacher[1])
        if state.gates is None or set(state.gates)!={'loss','profit'} or any(v not in (None,0,10,25,50,100) for v in state.gates.values()):raise ValueError('4V calibrated native gates required')
        frozen_bank(state.bank,(59,2),teacher[1]);key=(i.recipient,i.origin)
        if key in self.ledger_banks:raise ValueError('4V duplicate state')
        self.ledger_banks[key]=state
    def observe(self,trade,f,s,j,actual,actual_open,bar):
        if not super().observe(trade,f,s,j,actual,actual_open,bar):return 0
        try:
            a=self.obs[trade,s];t,r99,r61=event_projection(self.r99,self.trace,f,s,j+1)
            z=dict(x=a['x'],o=a['o'],s=np.array([s],'i1'),role=(a['x'][:,0]>0).astype('i1'),trace=t[None,:]);src=self.ledger_source
            tc=src.teacher_bank;feat=U['features'](z,'ledger',tc);teacher=U['teacher'](z,tc);scores=U['predict'](z,'ledger',tc,src.bank.get('ledger',{}));choice=int(U['select'](z,scores,src.gates.get('ledger',{}))[0]);advisory={}
            for key,origin in self.routes[trade,s]:
                state=self.ledger_banks.get((key,origin))
                if state is not None:
                    p=U['predict'](z,'ledger',{} if state.teacher is None else state.teacher.bank,state.bank)
                    advisory[key,origin]=MappingProxyType(dict(scores=ro(p[0]),choice=int(U['select'](z,p,state.gates)[0])));self.ledger_bank_reads+=1
            self.ledger_obs[trade,s]=dict(fill=f,event=j,trace=t,r99=r99,r61=r61,features=ro(feat[0]),teacher=ro(teacher[0]),scores=ro(scores[0]),choice=choice,advisory=MappingProxyType(advisory));return 1
        except Exception as e:self.error=repr(e);return 0
    def resolve(self,trade,f,s,j,now,req):
        if not super().resolve(trade,f,s,j,now,req):return 0
        try:
            a=self.ledger_obs[trade,s];assert a['event']==j and a['fill']==f
            self.ledger_res[trade,s]=None if a['choice']<0 else int(self.res[trade,s][0,a['choice']])
            self.native_res[trade,s]={k:None if p['choice']<0 else int(self.res[trade,s][0,p['choice']]) for k,p in a['advisory'].items()}
            return 1
        except Exception as e:self.error=repr(e);return 0
    def connect_ledger(self,contracts,r99,r61):
        assert self.error is None and set(self.ledger_obs)==set(self.obs) and set(self.ledger_res)==set(self.res),self.error
        src=self.ledger_source;rec=NativeLedgerContracts(src,contracts,r99,r61);checks=paths=requests=grades=nonempty=changed=unmatched=0
        for ident,p in tuple(rec.cache.items()):
            if p is None:continue
            trade,b,s=ident;a=self.ledger_obs[trade,s];z=dict(p['native_inputs']);assert a['fill']==p['fill'] and a['event']==p['event']
            for k,v in [('trace',a['trace'][None,:])]:np.testing.assert_array_equal(z[k],v);z[k]=v;checks+=v.size
            for name,original in [('features',p['features']),('teacher',p['teacher_values']),('scores',p['frozen_scores'])]:np.testing.assert_array_equal(a[name],original);checks+=a[name].size
            for name,ref in [('r99',p['r99_projection']),('r61',p['r61_projection'])]:
                if ref is None:assert a[name] is None
                else:np.testing.assert_array_equal(a[name],ref);checks+=ref.size
            assert p['choice']==a['choice'];rr=int(U['requests'](z,np.array([a['choice']],'i2'))[0]);assert rr==p['request'];v=self.ledger_res[trade,s];assert rr==(int(z['r'][0]) if v is None else v);requests+=1
            # grade the event-selected request using original latency settlement;
            # virtual baseline remains its own signed reference, not account cash.
            vals=[];known=[]
            for li,lat in enumerate(LAT):
                if b!=0 and rr==int(z['r'][0]):
                    # An unchanged virtual endpoint is evidence, not a new order.
                    value,k=z['ref'][:,li],z['rk'][:,li]
                else:
                    value,k,_=H['grade'](contracts.q,contracts.gap,z['f'],z['s'],np.array([rr],'i4'),lat)
                    if a['choice']>=0:
                        np.testing.assert_array_equal(value,z['v'][:,li,a['choice']]);np.testing.assert_array_equal(k,z['k'][:,li,a['choice']])
                    else:
                        np.testing.assert_array_equal(value,z['ref'][:,li]);np.testing.assert_array_equal(k,z['rk'][:,li])
                vals.append(value[0]);known.append(k[0]);grades+=1
            native_advisory={}
            for lane,v in a['advisory'].items():
                key,origin=lane;t=key[2:] if origin=='peer' else key[:2]
                if t!=(b,s):continue
                j=v['choice'];request=int(z['r'][0]) if j<0 else self.native_res[trade,s][lane]
                assert request==int(U['requests'](z,np.array([j],'i2'))[0]);same=request==int(z['r'][0]);cv=z['ref'][0] if same else z['v'][0,:,j];ck=z['rk'][0] if same else z['k'][0,:,j]
                native_advisory[lane]=MappingProxyType(dict(scores=v['scores'],choice=j,request=request,grade=ro(cv),grade_known=ro(ck),objective=ro(cv*(-1 if b==2 else 1))))
            rec.cache[ident]=MappingProxyType(dict(p,native_inputs=MappingProxyType(z),teacher_values=a['teacher'],features=a['features'],frozen_scores=a['scores'],choice=a['choice'],request=rr,event_grade=ro(np.array(vals,'i4')),event_grade_known=ro(np.array(known,bool)),native_advisory=MappingProxyType(native_advisory),observation_provenance='native_ledger_contract_event'))
            nonempty+=int(np.any(a['teacher']));changed+=int(a['choice']>=0);unmatched+=int(a['r61'] is None);paths+=1
        for key,rows in rec.histories.items():
            def get(p):return None if p is None else rec.cache[(int(p['contract']['evidence'][0]),p['book'],p['side'])]
            rec.histories[key]=[(i,get(a),get(b),ready) for i,a,b,ready in rows]
        rec.fit_bindings={};origins=set();blocked=0
        for key in rec.histories:
            for peer in (False,True):
                rows=[(b if peer else a) for _,a,b,_ in rec.read(key,rec.cutoff)];rows=[p for p in rows if p is not None]
                if not rows:continue
                t=key[2:] if peer else key[:2];origin='peer' if peer else 'own'
                for p in rows:assert (key,origin) in self.routes[int(p['contract']['evidence'][0]),p['side']] and p['event']<p['ready']
                z={k:np.concatenate([p['native_inputs'][k] for p in rows]) for k in rows[0]['native_inputs']};identity=FitIdentity('native',key,origin,t,'ledger',src.month,rec.cutoff);binding=LedgerBinding(identity,z,np.ones(len(z['f']),bool),None);rec.fit_bindings[identity]=binding;origins.add((key,origin))
                try:binding.fit();raise AssertionError('training unlocked')
                except PermissionError:blocked+=1
        return src,rec,dict(native_observations=len(self.ledger_obs),native_resolutions=len(self.ledger_res),matured_paths=paths,event_coordinates=checks,request_links=requests,grade_links=grades,nonzero_teacher_paths=nonempty,intervention_paths=changed,unmatched_r61_paths=unmatched,recipient_lanes=len({k for k,o in origins}),recipient_origins=len(origins),original_fit_bindings=len(rec.fit_bindings),blocked_fits=blocked,native_bank_reads=self.ledger_bank_reads,fit_called=False,authority_changed=False)
