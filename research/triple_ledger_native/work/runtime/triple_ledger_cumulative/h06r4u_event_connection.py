"""Native 4U observation -> original 13 contract requests -> matured learner.
Source scan runs on physical prefix; actual account execution remains unchanged.
"""
from collections import Counter
from types import MappingProxyType
from inspect import signature
from dataclasses import dataclass
import ctypes as C
import numpy as np
from h06r4u_pretraining import ContractSource, NativeContracts, U, H, W, D, MODES, CF, LAT, K, NA, ro, original_defs, fit_arguments
from h06r4r_event_consumer import api
from r99_r61_ordinary_consumers import LANES
P=C.c_void_p; I=C.c_int; IP=C.POINTER(I)
OBS=C.CFUNCTYPE(I,I,I,I,I,I,I,IP); RES=C.CFUNCTYPE(I,I,I,I,I,I,IP)
ORIGINAL=original_defs(D/'run.py',('ridge','fit'),(),dict(np=np,features=U['features'],actions=U['actions']))

@dataclass(frozen=True)
class FitIdentity:
    domain:str
    recipient:tuple
    origin:str
    teacher:tuple
    mode:str
    month:int
    frontier:int
@dataclass(frozen=True)
class FitState:
    identity:FitIdentity
    bank:object
class FitBinding:
    """Exact original fit() and predict() callable, with separate native state."""
    def __init__(self,identity,z,mask,*,prior_month=None,complete_frontier=False):
        self.identity=identity;self.prior_month=prior_month;self.complete_frontier=complete_frontier;self.mask=ro(np.asarray(mask,bool).copy());self.z={k:ro(np.asarray(v).copy()) for k,v in z.items()}
        book,side=identity.teacher;assert side in (0,1) and np.all(self.z['s']==side)
        sign=-1 if book==2 else 1
        if sign==-1:
            for k in ('v','ref'):self.z[k]=ro(-self.z[k])
        signature(ORIGINAL['fit']).bind(self.z,identity.mode,{},self.mask)
        signature(U['predict']).bind(self.z,identity.mode,{}, {})
        self.jobs=tuple(fit_arguments(z,identity.mode,{},self.mask,sign=sign))
        for job in self.jobs:
            assert job['x'].shape[1]==33 and job['known_x'].shape[1]==33
            assert np.isfinite(job['x']).all() and np.isfinite(job['y']).all()
            signature(ORIGINAL['ridge']).bind(job['x'],job['y']);signature(ORIGINAL['ridge']).bind(job['known_x'],job['known_y'])
    def fit(self,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
        if not self.complete_frontier or self.prior_month!=self.identity.month-1:raise ValueError('4U complete original earlier-month fold required')
        return FitState(self.identity,MappingProxyType({k:ro(v) for k,v in ORIGINAL['fit'](self.z,self.identity.mode,{},self.mask).items()}))
    def predict(self,state,z):
        if not isinstance(state,FitState) or state.identity!=self.identity:raise ValueError('4U native state identity mismatch')
        assert all(a.shape==(34,2) and not a.flags.writeable for a in state.bank.values())
        return U['predict'](z,self.identity.mode,{},state.bank)

class ContractEventConsumer:
    def __init__(self,lib,h,raw,month,cutoff):
        self.lib=lib;self.h=h;self.source=ContractSource(raw,month);self.q=self.source.q[:cutoff];self.gap=self.source.gap[:cutoff];self.cutoff=cutoff
        self.obs={};self.res={};self.routes={};self.native_banks={};self.native_bank_reads=0;self.error=None;self.last=-1;self.lanes=Counter();self.requests_checked=0
        self.cb=OBS(self.observe);self.rcb=RES(self.resolve);assert api(lib,'hg_h06r4u_bind',[P,OBS,RES])(h,self.cb,self.rcb)
    def bind_native_bank(self,state):
        """Advisory original inference only, for a future authorized prior fold.
        Never promote a fitted or source-reference bank into account authority."""
        if not isinstance(state,FitState):raise ValueError('4U typed native state required')
        i=state.identity;teacher=i.recipient[2:] if i.origin=='peer' else i.recipient[:2]
        if i.domain!='native' or i.month!=self.source.month or i.recipient not in LANES or i.teacher!=teacher or i.mode not in MODES or i.origin not in ('own','peer') or teacher[0]<0:raise ValueError('4U mismatched native state')
        if self.obs:raise ValueError('4U bank binding before first observation only')
        if any(w.shape!=(34,2) or w.flags.writeable or not np.isfinite(w).all() or g//2!=teacher[1] or j not in U['actions'](i.mode) for (g,j),w in state.bank.items()):raise ValueError('4U invalid original native coefficient shape')
        key=(i.recipient,i.origin,i.mode)
        if key in self.native_banks:raise ValueError('4U duplicate native state')
        self.native_banks[key]=state
    def observe(self,trade,f,s,j,actual,actual_open,bar):
        try:
            assert self.last<=j<self.cutoff and (trade,s) not in self.obs;self.last=j
            x,o,req,b,oracle=U['scan'](self.q[:j+1],self.gap[:j+1],[f],[s],[-1],False)
            assert o[0]==j-f and req[0,0]==j-f and (req[0,1:]==-1).all() and oracle[0]==NA
            np.ctypeslib.as_array(bar,shape=(26,))[:]=b.ravel()
            z=dict(x=x,o=o,s=np.array([s],'i1'),role=(x[:,0]>0).astype('i1'))
            forecast={};choice={}
            for mode in MODES:
                p=U['predict'](z,mode,{},self.source.bank.get(mode,{}));a=U['select'](z,p,self.source.gates.get(mode,{}));forecast[mode]=ro(p[0]);choice[mode]=int(a[0])
            teachers={(1,s),(2,s)}
            if actual==s and actual_open:teachers.add((0,s))
            self.routes[trade,s]={(key,origin) for key in LANES for origin,teacher in [('own',key[:2]),('peer',key[2:])] if teacher in teachers}
            advisory={}
            for key,origin in self.routes[trade,s]:
                for mode in MODES:
                    bank=self.native_banks.get((key,origin,mode))
                    if bank is not None:
                        advisory[key,origin,mode]=ro(U['predict'](z,mode,{},bank.bank)[0]);self.native_bank_reads+=1
            self.obs[trade,s]=dict(advisory=MappingProxyType(advisory),fill=f,event=j,actual=actual,actual_open=bool(actual_open),x=ro(x),o=ro(o),bar=ro(b),forecasts=forecast,choices=choice)
            return 1
        except Exception as e:self.error=repr(e);return 0
    def resolve(self,trade,f,s,j,now,req):
        try:
            a=self.obs[trade,s];assert a['fill']==f and a['event']==j and (trade,s) not in self.res and j<now<self.cutoff
            v=np.ctypeslib.as_array(req,shape=(K,)).copy();assert v[0]==j-f and np.all((v[1:]==-1)|((v[1:]>j-f)&(v[1:]<=now-f)))
            # Independent original prefix resolution for every original action.
            _,_,want,_,_=U['scan'](self.q[:now+1],self.gap[:now+1],[f],[s],[-1],True)
            np.testing.assert_array_equal(v,want[0]);self.requests_checked+=K
            self.res[trade,s]=ro(v[None,:]);return 1
        except Exception as e:self.error=repr(e);return 0
    def connect(self,trace_receiver,execution):
        assert self.error is None,self.error
        count=api(self.lib,'hg_h06r4u_count',[P,I],C.c_int64)
        assert count(self.h,0)==len(self.obs) and count(self.h,1)==len(self.res)
        rec=NativeContracts(self.source,trace_receiver,execution);original=rec.cache.copy();paths=checks=0
        for ident,p in original.items():
            if p is None:continue
            trade,b,s=ident;a=self.obs[trade,s];v=self.res[trade,s];z=dict(p['source_inputs']);assert a['fill']==p['fill'] and a['event']==p['event']
            if b==0:assert a['actual']==s and a['actual_open']
            for name,val in [('x',a['x']),('o',a['o']),('bar',a['bar']),('req',v)]:
                np.testing.assert_array_equal(val,z[name]);z[name]=val;checks+=val.size
            vals=[];known=[]
            for lat in LAT:
                w=[];k=[]
                for j in range(K):
                    vv,kk,_=H['grade'](rec.q,rec.gap,z['f'],z['s'],v[:,j],lat);w.append(vv);k.append(kk)
                vals.append(np.column_stack(w));known.append(np.column_stack(k))
            for name,val in [('v',np.stack(vals,axis=1)),('k',np.stack(known,axis=1))]:np.testing.assert_array_equal(val,z[name]);z[name]=ro(val);checks+=val.size
            requests={}
            for mode in MODES:
                np.testing.assert_allclose(a['forecasts'][mode],p['forecasts'][mode],rtol=3e-6,atol=3e-6)
                requests[mode]=int(U['requests'](z,np.array([a['choices'][mode]],'i2'))[0]);assert requests[mode]==p['reference_requests'][mode]
            rec.cache[ident]=MappingProxyType(dict(p,source_inputs=MappingProxyType(z),forecasts=MappingProxyType(a['forecasts']),reference_requests=MappingProxyType(requests),observation_provenance='native_contract_event'))
            paths+=1
        for key,rows in rec.histories.items():
            def get(p):return None if p is None else rec.cache[(int(p['evidence'][0]),p['book'],p['side'])]
            rec.histories[key]=[(ident,get(a),get(b),ready) for ident,a,b,ready in rows]
            for _,a,b,ready in rec.histories[key]:
                for origin,p in [('own',a),('peer',b)]:
                    if p is None:continue
                    assert (key,origin) in self.routes[int(p['evidence'][0]),p['side']] and p['event']<ready
        rec.fit_bindings={};bindings=blocked=0;origins=set();lanes=set()
        for key in rec.histories:
            for peer in (False,True):
                if peer and key[2]<0:continue
                rows=[r[2 if peer else 1] for r in rec.read(key,rec.cutoff)];rows=[p for p in rows if p is not None]
                if not rows:continue
                z={k:np.concatenate([r['source_inputs'][k] for r in rows]) for k in rows[0]['source_inputs']};teacher=key[2:] if peer else key[:2]
                for mode in MODES:
                    identity=FitIdentity('native',key,'peer' if peer else 'own',teacher,mode,self.source.month,rec.cutoff);binding=FitBinding(identity,z,np.ones(len(z['f']),bool));rec.fit_bindings[identity]=binding;bindings+=1;origins.add((key,peer));lanes.add(key)
                    try:binding.fit();raise AssertionError('training unlocked')
                    except PermissionError:blocked+=1
        return self.source,rec,dict(native_observations=len(self.obs),native_resolutions=len(self.res),original_prefix_requests=self.requests_checked,matured_paths=paths,event_coordinates=checks,recipient_lanes=len(lanes),recipient_origins=len(origins),original_fit_bindings=bindings,blocked_fits=blocked,native_bank_reads=self.native_bank_reads,fit_called=False,authority_changed=False)
