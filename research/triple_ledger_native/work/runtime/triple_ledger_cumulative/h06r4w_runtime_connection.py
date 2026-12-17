"""Additive 4W state and request consumer, using original native maturity callbacks.
No fitted state is created here. Historical source is never a native model bank.
"""
from h06r4w_event_connection import MemoryEventConsumer,MatureMemory,NativeMemoryContracts,api,P,C
from h06r4w_event_dispatch import MemoryState,connect_observed_bindings
from h06r4w_chronological_dispatch import verify_native_folds
from h06r4v_event_connection import frozen_bank,ro,U,H,LAT,LANES,MappingProxyType,np


def validate_native_state(state,month):
    if not isinstance(state,MemoryState):raise ValueError('4W typed native state required')
    i=state.identity;t=i.recipient[2:] if i.origin=='peer' else i.recipient[:2]
    if i.domain!='native' or i.mode!='memory' or i.month!=month or i.recipient not in LANES or i.origin not in ('own','peer') or i.teacher!=t or t[0]<0:raise ValueError('4W invalid native state identity')
    if state.teacher is None and month>2:raise ValueError('4W earlier native teacher required')
    if state.teacher is not None:
        a=state.teacher.identity
        if (a.domain,a.recipient,a.origin,a.teacher,a.decision_month,a.source_month)!=('native',i.recipient,i.origin,t,month,month-2):raise ValueError('4W wrong native teacher')
        frozen_bank(state.teacher.bank,(34,),t[1])
    if state.gates is None or set(state.gates)!={'loss','profit'} or any(v not in (None,0,10,25,50,100) for v in state.gates.values()):raise ValueError('4W calibrated native gates required')
    frozen_bank(state.bank,(67,2),t[1])
    return i.recipient,i.origin


class CompleteMemoryConsumer(MemoryEventConsumer):
    def __init__(self,*args,**kw):
        self.memory_banks={};self.policy_streams={};self.policy_obs={};self.policy_mature={};self.memory_res={};self.policy_res={};self.memory_bank_reads=0
        super().__init__(*args,**kw)
    def bind_memory_bank(self,state):
        if self.obs:raise ValueError('4W bind before first observation')
        lane=validate_native_state(state,self.source.month)
        if lane in self.memory_banks:raise ValueError('4W duplicate state')
        self.memory_banks[lane]=state;self.policy_streams[lane]=MatureMemory()
    def observe(self,trade,f,s,j,actual,actual_open,bar):
        if not super().observe(trade,f,s,j,actual,actual_open,bar):return 0
        try:
            a=self.obs[trade,s];trace=self.ledger_obs[trade,s]['trace'];z=dict(x=a['x'],o=a['o'],s=np.array([s],'i1'),role=(a['x'][:,0]>0).astype('i1'),trace=trace[None,:]);dt=int(self.q['t'][j])
            for lane in self.routes[trade,s]:
                state=self.memory_banks.get(lane)
                if state is None:continue
                tc={} if state.teacher is None else state.teacher.bank;mem=self.policy_streams[lane].at(dt)
                p=U['predict'](z,'memory',tc,state.bank,mem[None,:]);choice=int(U['select'](z,p,state.gates)[0])
                self.policy_obs[trade,lane]=dict(memory=mem,features=ro(U['features'](z,'memory',tc,mem[None,:])[0]),scores=ro(p[0]),choice=choice,event=j,fill=f);self.memory_bank_reads+=1
            return 1
        except Exception as e:self.error=repr(e);return 0
    def resolve(self,trade,f,s,j,now,req):
        if not super().resolve(trade,f,s,j,now,req):return 0
        try:
            rr=self.res[trade,s][0]
            for b in (0,1,2):
                ident=(trade,b,s);a=self.memory_obs.get(ident)
                if a is not None:self.memory_res[ident]={kind:None if a[kind]['choice']<0 else int(rr[a[kind]['choice']]) for kind in ('observed','combined')}
            for lane in self.routes[trade,s]:
                a=self.policy_obs.get((trade,lane))
                if a is not None:self.policy_res[trade,lane]=None if a['choice']<0 else int(rr[a['choice']])
            return 1
        except Exception as e:self.error=repr(e);return 0
    def mature(self,trade,f,b,s,j,request,ptr):
        if not super().mature(trade,f,b,s,j,request,ptr):return 0
        try:
            ident=(trade,b,s);m=self.memory_mature.get(ident)
            if m is None:return 1
            tm=int(self.q['t'][f])+32000
            for lane in self.routes[trade,s]:
                a=self.policy_obs.get((trade,lane));key,origin=lane;t=key[2:] if origin=='peer' else key[:2]
                if a is None or t!=(b,s):continue
                r=self.policy_res[trade,lane];cash=m['observed_cash'];known=m['observed_known']
                if r is not None and r!=m['request']:
                    v,k,_=H['grade'](self.q[:j+1],self.gap[:j+1],np.array([f],'i4'),np.array([s],'i1'),np.array([r],'i4'),0);cash=int(v[0]);known=bool(k[0])
                self.policy_streams[lane].add(tm,cash,m['oracle'],known)
                self.policy_mature[trade,lane]=dict(cash=cash,known=known,ready=j)
            return 1
        except Exception as e:self.error=repr(e);return 0
    def _grade(self,z,choice,resolved,book):
        r=int(U['requests'](z,np.array([choice],'i2'))[0]);assert r==(int(z['r'][0]) if resolved is None else resolved)
        v=[];k=[]
        for li,lat in enumerate(LAT):
            if r==int(z['r'][0]):
                # Reference is an existing book endpoint. The observed 4W
                # memory mask can be stricter than a later executable quote.
                a,b=z['ref'][:,li],z['rk'][:,li]
                if book==0:
                    v0,k0,_=H['grade'](self.q,self.gap,z['f'],z['s'],np.array([r],'i4'),lat)
                    assert not (b&~k0).any()
                    np.testing.assert_array_equal(a[b],v0[b])
            else:
                a,b,_=H['grade'](self.q,self.gap,z['f'],z['s'],np.array([r],'i4'),lat)
                if choice>=0:
                    np.testing.assert_array_equal(a,z['v'][:,li,choice]);np.testing.assert_array_equal(b,z['k'][:,li,choice])
                else:
                    np.testing.assert_array_equal(a,z['ref'][:,li]);np.testing.assert_array_equal(b,z['rk'][:,li])
            v.append(int(a[0]));k.append(bool(b[0]))
        cash=ro(np.array(v,'i4'));known=ro(np.array(k,bool))
        return MappingProxyType(dict(request=r,cash=cash,known=known,objective=ro(cash*(-1 if book==2 else 1))))
    def _connect_event_memory(self,ledger):
        # Original frozen batch evaluator remains a separate witness. Nonempty
        # teacher heads use BLAS and may round differently in batch vs single
        # calls. Require exact memory and identical-shape original transforms,
        # plus unchanged frozen decisions, rather than enlarging a tolerance.
        assert self.error is None,self.error
        assert api(self.lib,'hg_h06r4w_count',[P],C.c_int64)(self.h)==self.memory_deliveries
        src=self.memory_source;rec=NativeMemoryContracts(src,ledger);checks=paths=nonzero=0;batch_max=feature_batch_max=0.
        for ident,p in tuple(rec.cache.items()):
            if p is None:continue
            a=self.memory_obs[ident];m=self.memory_mature[ident];assert a['event']==p['event'] and a['fill']==p['fill'] and m['maturity']<=p['ready']
            z=p['native_inputs']
            np.testing.assert_array_equal(a['observed']['memory'],p['observed_memory']);np.testing.assert_array_equal(a['combined']['memory'],p['combined_memory']);checks+=16
            single_feat=U['features'](z,'memory',src.teacher_bank)[0];single=U['predict'](z,'memory',src.teacher_bank,src.bank.get('memory',{}))[0]
            np.testing.assert_array_equal(single_feat,a['observed']['features']);np.testing.assert_array_equal(single,a['observed']['scores']);checks+=len(single_feat)+len(single)
            batch_max=max(batch_max,float(np.max(np.abs(single-p['frozen_scores']))));feature_batch_max=max(feature_batch_max,float(np.max(np.abs(single_feat-p['features']))))
            # Independently reconstruct the original combined-policy single-event
            # forecast and selected request with its separate memory coordinates.
            combined=U['predict'](z,'memory',src.teacher_bank,src.bank.get('memory',{}),p['combined_memory'][None,:]);np.testing.assert_array_equal(combined[0],a['combined']['scores']);checks+=combined.size
            assert int(U['select'](z,combined,src.gates.get('memory',{}))[0])==a['combined']['choice']==p['combined_choice']
            assert a['observed']['choice']==p['choice']
            assert m['observed_cash']==p['observed_signed_cash'] and m['observed_known']==p['observed_known']
            assert (m['combined_cash'] if m['combined_known'] else None)==p['combined_modeled_cash']
            zz=dict(z,mem=a['observed']['memory'][None,:]);nonzero+=int(np.any(a['observed']['memory']));paths+=1
            rec.cache[ident]=MappingProxyType(dict(p,native_inputs=MappingProxyType(zz),observed_memory=a['observed']['memory'],combined_memory=a['combined']['memory'],features=a['observed']['features'],frozen_scores=a['observed']['scores'],observation_provenance='native_memory_event',maturity_event=m['maturity']))
        for key,rows in rec.histories.items():
            def get(p):return None if p is None else rec.cache[(int(p['ledger']['contract']['evidence'][0]),p['book'],p['side'])]
            rec.histories[key]=[(i,get(a),get(b),r) for i,a,b,r in rows]
        return src,rec,dict(native_maturity_callbacks=self.memory_deliveries,eligible_maturity_records=len(self.memory_mature),native_observations=len(self.memory_obs),matured_paths=paths,exact_event_coordinates=checks,nonzero_observed_memory_paths=nonzero,max_batched_forecast_difference=batch_max,max_batched_feature_difference=feature_batch_max,recipient_lanes=sum(bool(v) for v in rec.histories.values()),rejected=dict(self.memory_rejected),fit_called=False,authority_changed=False)
    def connect_memory(self,ledger):
        src,rec,report=self._connect_event_memory(ledger);links=grades=active=advice=0
        for ident,p in tuple(rec.cache.items()):
            if p is None:continue
            trade,b,s=ident;z=p['native_inputs'];a=self.memory_obs[ident];requests=self.memory_res[ident];g={}
            for kind in ('observed','combined'):
                zz=z if kind=='observed' else p['ledger']['native_inputs']
                g[kind]=self._grade(zz,a[kind]['choice'],requests[kind],b);links+=1;grades+=len(LAT);active+=int(a[kind]['choice']>=0)
            advisory={}
            for lane in self.routes[trade,s]:
                k,origin=lane;t=k[2:] if origin=='peer' else k[:2];v=self.policy_obs.get((trade,lane))
                if t!=(b,s) or v is None:continue
                m=self.policy_mature[trade,lane];grade=self._grade(z,v['choice'],self.policy_res[trade,lane],b)
                assert not m['known'] or grade['cash'][0]==m['cash']
                advisory[lane]=MappingProxyType(dict(v,grade=grade,maturity=m['ready']));advice+=1
            rec.cache[ident]=MappingProxyType(dict(p,event_grades=MappingProxyType(g),native_memory_advisory=MappingProxyType(advisory)))
        for key,rows in rec.histories.items():
            def get(p):return None if p is None else rec.cache[(int(p['ledger']['contract']['evidence'][0]),p['book'],p['side'])]
            rec.histories[key]=[(i,get(a),get(b),r) for i,a,b,r in rows]
        report.update(connect_observed_bindings(rec));report.update(verify_native_folds(rec));report.update(request_links=links,latency_grade_checks=grades,source_reference_interventions=active,native_advisory_paths=advice,native_bank_reads=self.memory_bank_reads)
        return src,rec,report
