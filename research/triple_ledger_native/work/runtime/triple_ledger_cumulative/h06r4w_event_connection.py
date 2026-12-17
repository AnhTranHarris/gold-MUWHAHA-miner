"""4W original chronological memory, captured inside native quote events.
Original frozen policy memory and observed signed book memory are disjoint.
No model fit, no actual execution intervention. Candidate pending full dispatch.
"""
from bisect import bisect_left
from collections import Counter
import ctypes as C
from h06r4v_event_connection import LedgerEventConsumer, U,H,K,ro,LANES,MappingProxyType
from h06r4u_event_connection import api,P,I
from h06r4w_pretraining import MemoryContractSource,NativeMemoryContracts
import numpy as np
MATURE=C.CFUNCTYPE(I,I,I,I,I,I,I,C.POINTER(C.c_int64))

class MatureMemory:
    """Original cumulative-sum recurrence; no observations before strict maturity."""
    def __init__(self):self.t=[];self.cs=[np.zeros(4,'i8')]
    def add(self,t,cash,oracle,known):
        if not known:return
        assert not self.t or self.t[-1]<=t
        corrected=oracle>0 and oracle>cash
        self.t.append(t);self.cs.append(self.cs[-1]+np.array([1,cash,int(corrected),oracle-cash if corrected else 0],'i8'))
    def at(self,dt):
        r=bisect_left(self.t,dt);out=[]
        for win in (120000,1800000):
            l=bisect_left(self.t,dt-win);n,v,c,g=self.cs[r]-self.cs[l];out.extend([np.log1p(n)/8,np.tanh(v/max(n,1)/100),c/max(n,1),np.tanh(g/max(c,1)/100)])
        return ro(np.asarray(out,'f4'))

class MemoryEventConsumer(LedgerEventConsumer):
    def __init__(self,lib,h,raw,month,cutoff,live4t,r99):
        self.memory_source=MemoryContractSource(raw,month)
        self.memory_streams={(b,s,kind):MatureMemory() for b in range(3) for s in range(2) for kind in ('observed','combined')}
        self.memory_obs={};self.memory_mature={};self.memory_rejected=Counter();self.memory_deliveries=0;self.memory_last=-1
        super().__init__(lib,h,raw,month,cutoff,live4t,r99)
        self.mc=MATURE(self.mature);assert api(lib,'hg_h06r4w_bind',[P,MATURE])(h,self.mc)
    def observe(self,trade,f,s,j,actual,actual_open,bar):
        if not super().observe(trade,f,s,j,actual,actual_open,bar):return 0
        try:
            a=self.obs[trade,s];trace=self.ledger_obs[trade,s]['trace'];src=self.memory_source;dt=int(self.q['t'][j]);z=dict(x=a['x'],o=a['o'],s=np.array([s],'i1'),role=(a['x'][:,0]>0).astype('i1'),trace=trace[None,:])
            assert self.memory_last<=j
            for b in (0,1,2):
                if b==0 and not (actual==s and actual_open):continue
                modes={}
                for kind in ('observed','combined'):
                    mem=self.memory_streams[b,s,kind].at(dt);p=U['predict'](z,'memory',src.teacher_bank,src.bank.get('memory',{}),mem[None,:]);choice=int(U['select'](z,p,src.gates.get('memory',{}))[0]);feat=U['features'](z,'memory',src.teacher_bank,mem[None,:]);modes[kind]=dict(memory=mem,choice=choice,scores=ro(p[0]),features=ro(feat[0]))
                self.memory_obs[trade,b,s]=dict(fill=f,event=j,**modes)
            return 1
        except Exception as e:self.error=repr(e);return 0
    def mature(self,trade,f,b,s,j,request,ptr):
        try:
            assert self.memory_last<=j<self.cutoff;self.memory_last=j;self.memory_deliveries+=1
            e=np.ctypeslib.as_array(ptr,shape=(36,)).copy();tm=int(self.q['t'][f])+32000;assert int(self.q['t'][j])>tm and e[0]==trade and e[1]==f and e[4]==b and e[5]==s
            ident=(trade,b,s);a=self.memory_obs.get(ident);q=self.q[:j+1];gap=self.gap[:j+1];front=int(np.searchsorted(q['t'],q['t'][f]+30000,side='right'))
            if a is None or not e[7] or not f<request<=int(e[10])<front:
                self.memory_rejected['no_eligible_book_path']+=1;return 1
            x,o,req,bar,oracle=U['scan'](q,gap,[f],[s],[request-f],True)
            if o[0]<=0:self.memory_rejected['endpoint_before_observation']+=1;return 1
            assert a['event']==f+o[0];np.testing.assert_array_equal(x,self.obs[trade,s]['x']);np.testing.assert_array_equal(req,self.res[trade,s]);assert front<=j and int(e[8])<j
            if b==0:
                v,k,_=H['grade'](q,gap,np.array([f],'i4'),np.array([s],'i1'),np.array([request-f],'i4'),0);cash=int(v[0]);known=bool(k[0]);assert not known or cash==e[9]
            else:cash=int(e[9]);known=True
            ready=max(front,int(e[8]),int(e[10]));ok=known and int(q['t'][ready])<=tm
            # The original combined policy uses the selected candidate's own
            # hypothetical outcome, not a modification of Actual cash.
            c=a['combined']['choice'];cc,ck=cash,known
            if c>=0:
                v,k,_=H['grade'](q,gap,np.array([f],'i4'),np.array([s],'i1'),req[:,c],0);cc,ck=int(v[0]),bool(k[0])
            self.memory_streams[b,s,'observed'].add(tm,cash,int(oracle[0]),ok)
            self.memory_streams[b,s,'combined'].add(tm,cc,int(oracle[0]),ck)
            self.memory_mature[ident]=dict(maturity=j,ready=ready,observed_cash=cash,observed_known=ok,combined_cash=cc,combined_known=ck,oracle=int(oracle[0]),request=request-f)
            return 1
        except Exception as e:self.error=repr(e);return 0
    def connect_memory(self,ledger):
        assert self.error is None,self.error
        assert api(self.lib,'hg_h06r4w_count',[P],C.c_int64)(self.h)==self.memory_deliveries
        src=self.memory_source;rec=NativeMemoryContracts(src,ledger);checks=0;paths=0;nonzero=0;batch_max=0.
        for ident,p in rec.cache.items():
            if p is None:continue
            a=self.memory_obs[ident];m=self.memory_mature[ident];assert a['event']==p['event'] and a['fill']==p['fill'] and m['maturity']<=p['ready']
            for name,ref in [('memory','observed_memory'),('features','features')]:
                np.testing.assert_array_equal(a['observed'][name],p[ref]);checks+=len(p[ref])
            np.testing.assert_array_equal(a['combined']['memory'],p['combined_memory']);checks+=8
            single=U['predict'](p['native_inputs'],'memory',src.teacher_bank,src.bank.get('memory',{}))[0]
            np.testing.assert_array_equal(single,a['observed']['scores']);checks+=len(single)
            batch_max=max(batch_max,float(np.max(np.abs(single-p['frozen_scores']))))
            assert a['observed']['choice']==p['choice'] and a['combined']['choice']==p['combined_choice']
            assert m['observed_cash']==p['observed_signed_cash'] and m['observed_known']==p['observed_known']
            assert (m['combined_cash'] if m['combined_known'] else None)==p['combined_modeled_cash']
            z=dict(p['native_inputs'],mem=a['observed']['memory'][None,:]);nonzero+=int(np.any(a['observed']['memory']));paths+=1
            rec.cache[ident]=MappingProxyType(dict(p,native_inputs=MappingProxyType(z),observed_memory=a['observed']['memory'],combined_memory=a['combined']['memory'],features=a['observed']['features'],frozen_scores=a['observed']['scores'],observation_provenance='native_memory_event',maturity_event=m['maturity']))
        for key,rows in rec.histories.items():
            def get(p):return None if p is None else rec.cache[(int(p['ledger']['contract']['evidence'][0]),p['book'],p['side'])]
            rec.histories[key]=[(i,get(a),get(b),r) for i,a,b,r in rows]
        lanes=sum(bool(v) for v in rec.histories.values())
        return src,rec,dict(native_maturity_callbacks=self.memory_deliveries,eligible_maturity_records=len(self.memory_mature),native_observations=len(self.memory_obs),matured_paths=paths,exact_event_coordinates=checks,nonzero_observed_memory_paths=nonzero,max_batched_forecast_difference=batch_max,recipient_lanes=lanes,rejected=dict(self.memory_rejected),fit_called=False,authority_changed=False)
