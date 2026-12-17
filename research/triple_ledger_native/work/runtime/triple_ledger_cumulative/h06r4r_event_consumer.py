"""Native quote-event 4R observer with independent recipient identities.
No fit or order authority; predictions are frozen source references until a
separately trained, provenance-checked native bank is supplied. Virtual
observations do not use eventual extrema, which remain delayed label masks.
"""
import ctypes as C
from collections import Counter
from types import MappingProxyType,SimpleNamespace
import sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path
from h06r4c_pretraining import ro
import numpy as np
from h06r4r_observed_consumer import ObservedDispatch
from h06r4r_complete_calibration import _ORIGINAL, original_requests
from h06r4r_pretraining import EconomicSource, RaceSource
from h06r4q_pretraining import AGES
from r99_r61_ordinary_consumers import LANES
CALLBACK=C.CFUNCTYPE(C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_int)

def api(lib,n,args,ret=C.c_int):
    f=getattr(lib,n);f.argtypes=args;f.restype=ret;return f

def snapshot(out,ordinal):
    take=np.flatnonzero(out['events']==ordinal)
    if not len(take):raise ValueError('missing original 4R landmark')
    # Keep the entire prefix request, not a fabricated current exit.
    ref=out['reference']; modes={} if ref is None else {m:(v['features'][take],v['scores'][take],v['requests']) for m,v in ref['modes'].items()}
    return out['basis'][take],modes

class EventConsumer:
    def __init__(self,lib,handle,source,*,sink=None,banks=None,retain_witness=False):
        self.lib=lib;self.handle=handle;self.source=source
        self.dispatch=ObservedDispatch(SimpleNamespace(source=source,histories={k:() for k in LANES}))
        self.banks=MappingProxyType(dict(banks or {}));self.sink=sink
        self.last=-1;self.error=None;self.calls=0;self.counts=Counter();self.teacher_counts=Counter();self.masks=Counter();self.events={} if retain_witness else None
        self.last_packet={};self.label_rows=0;self.reference_coordinates=0;self.native_reads=0
        # Bounded memory: persist only original observed basis rows and clock
        # identity, not future labels or full per-recipient copies.
        self._temp=TemporaryDirectory(prefix='tl_4r_live_');self.journal=sqlite3.connect(str(Path(self._temp.name)/'observed.sqlite'))
        self.journal.execute('CREATE TABLE observed(trade INTEGER,side INTEGER,landmark INTEGER,event INTEGER,fill INTEGER,actual_side INTEGER,actual_open INTEGER,basis BLOB,PRIMARY KEY(trade,side,landmark)) WITHOUT ROWID')
        for key,origin in self.banks:
            if key not in LANES or origin not in ('own','peer'):raise ValueError('invalid 4R bank key')
        self.cb=CALLBACK(self._callback)
        if not api(lib,'hg_h06r4r_observed_bind',[C.c_void_p,CALLBACK])(handle,self.cb):raise ValueError('4R event bind failed')
    def _callback(self,trade,fill,side,ordinal,mask,actual_open):
        try:
            if not (self.last<=ordinal and fill<ordinal<len(self.source.q) and side in (0,1) and actual_open in (0,1) and 0<mask<128):raise ValueError('4R event clock')
            self.last=ordinal;self.calls+=1;self.masks[mask]+=1
            # Independent scanner check of the physical event prefix; no future
            # settlement, event label, final virtual extremum, or next quote.
            q=self.source.q[:ordinal+1];t=q['t'];age=t[ordinal]-t[fill]
            expected=sum(1<<a for a,ms in enumerate(AGES) if t[ordinal-1]<t[fill]+ms<=t[ordinal]);assert expected==mask and age<=30000
            assert self.source.gap[ordinal]==self.source.gap[fill]
            available={(1,0),(1,1),(2,0),(2,1)}
            if actual_open:available.add((0,side))
            # Exact frozen reference computation depends on side and prefix,
            # not recipient. Reuse only that immutable read-only result. Native
            # banks are evaluated separately for each recipient/origin.
            ref={s:self.dispatch.observed((1,s,-1,0),fill,ordinal+1) for s in (0,1)}
            for s,out in ref.items():
                assert out['native'] is None and not out['authority_changed']
                assert int(np.sum(out['events']==ordinal))==mask.bit_count()
                basis,modes=snapshot(out,ordinal)
                self.reference_coordinates+=basis.size+sum(x.size+y.size for x,y,_ in modes.values())
                slots=[a for a in range(len(AGES)) if mask&(1<<a)]
                assert len(slots)==len(basis)
                self.journal.executemany('INSERT INTO observed VALUES(?,?,?,?,?,?,?,?)',[(trade,s,a,ordinal,fill,side,actual_open,np.ascontiguousarray(row,dtype='<f4').tobytes()) for a,row in zip(slots,basis)])
            if self.calls%1024==0:self.journal.commit()
            if self.events is not None:
                ident=(trade,ordinal);assert ident not in self.events
                self.events[ident]=(fill,side,mask,actual_open,ref)
            for key in LANES:
                if key[:2] not in available:continue
                for origin in ('own','peer'):
                    teacher=key[:2] if origin=='own' else key[2:]
                    if teacher not in available:continue
                    bank=self.banks.get((key,origin));out=ref[teacher[1]]
                    native=None if bank is None else self.dispatch.observed(key,fill,ordinal+1,origin=='peer',bank)['native']
                    # Frozen source predictions retain reference identity; no
                    # book-specific coefficients or label values are synthesized.
                    packet=MappingProxyType(dict(recipient=key,origin=origin,teacher=teacher,trade=trade,fill=fill,event=ordinal,received_frontier=ordinal+1,landmark_mask=mask,reference=out['reference'],basis=out['basis'],events=out['events'],native=native,actual_request_open=bool(actual_open),authority_changed=False))
                    self.last_packet[(key,origin)]=packet
                    self.counts[(key,origin)]+=1;self.teacher_counts[teacher]+=1;self.native_reads+=int(native is not None)
                    if self.sink:self.sink(packet)
            return 1
        except Exception as exc:
            self.error=repr(exc);return 0
    def receipt(self):
        native=api(self.lib,'hg_h06r4r_observed_count',[C.c_void_p],C.c_int64)(self.handle)
        assert self.error is None and native==self.calls
        return dict(status='NONEMPTY_NATIVE_EVENT_WITNESS' if native else 'SMOKE_ONLY_NO_NATIVE_RECORDS',native_quote_callbacks=native,recipient_lanes=len({k for k,o in self.counts}),recipient_origins=len(self.counts),book_sides=len(self.teacher_counts),lane_counts={str(k):v for k,v in self.counts.items()},teacher_counts={str(k):v for k,v in self.teacher_counts.items()},source_reference_coordinates=self.reference_coordinates,landmark_masks=dict(self.masks),native_bank_reads=self.native_reads,fit_called=False,authority_changed=False,stored_witnesses=len(self.events) if self.events is not None else 0,retained_latest_packets=len(self.last_packet))
    def connect_matured(self,receiver):
        """Bind actual observed-event matrices to the existing matured receiver.
        Original economic/first-passage labels, masks, signed cash and clocks
        remain immutable. The source frozen forecast retains its batch semantics.
        No new fit or order authority. Fail closed if a required event is absent.
        """
        self.receipt();self.journal.commit();rebuilt={};observations=coords=0
        for identity,p in receiver.cache.items():
            ev=p['race']['evidence'];trade=int(ev[0]);fill=int(ev[1]);side=p['side'];book=p['book']
            stored={a:(j,f,s,active,x) for a,j,f,s,active,x in self.journal.execute('SELECT landmark,event,fill,actual_side,actual_open,basis FROM observed WHERE trade=? AND side=? ORDER BY landmark',(trade,side))}
            basis=[]
            for a,j in zip(p['race']['landmark'],p['event']):
                assert int(a) in stored,('4R required event not observed',identity,int(a))
                e,f,s,active,x=stored[int(a)];assert e==j and f==fill and e<p['ready']
                if book==0:assert active and s==side
                basis.append(np.frombuffer(x,'<f4'))
            basis=ro(np.array(basis,dtype='f4'));np.testing.assert_array_equal(basis,p['basis'])
            n=len(basis);z=dict(i=np.zeros(n,'i4'),g=p['group'],basis=basis,trace=p['trace'],r=np.array([p['race']['boundary']-fill],'i4'),off=(p['event']-fill).astype('i4'))
            ap,sp=receiver.source.forecasts(z);np.testing.assert_array_equal(ap,p['actual_hazard']);np.testing.assert_array_equal(sp,p['source_hazard'])
            features={m:ro(_ORIGINAL['feats'](z,m,ap,sp)) for m in p['features']}
            for m,v in features.items():np.testing.assert_array_equal(v,p['features'][m])
            rebuilt[identity]=MappingProxyType(dict(p,basis=basis,features=MappingProxyType(features),observation_provenance='native_quote_event'))
            observations+=n;coords+=basis.size+sum(v.size for v in features.values())
        # Original packet cache and all own/peer histories point to the
        # same immutable event-observed matrices used by learner_arguments.
        def replace(p):
            if p is None:return None
            return rebuilt[(int(p['race']['evidence'][0]),p['book'],p['side'])]
        for key,rows in receiver.histories.items():
            receiver.histories[key]=[(identity,replace(a),replace(b),ready) for identity,a,b,ready in rows]
        receiver.cache=rebuilt
        return dict(event_observed_matured_paths=len(rebuilt),event_observed_matured_landmarks=observations,event_observed_learner_coordinates=coords,recipient_lanes=sum(bool(v) for v in receiver.histories.values()),unmatched_required_events=0,fit_called=False)
    def close(self):
        self.journal.close();self._temp.cleanup()
    def compare_matured(self,receiver):
        if self.events is None:raise ValueError('witness retention required for audit')
        rows=coords=requests=0;lanes=set();checked=set();max_batch_score_delta=0.;max_batch_feature_delta=0.
        for key in receiver.histories:
            for inp in receiver.target_inputs(key,receiver.cutoff):
                for origin in ('own','peer'):
                    p=inp[origin]
                    if p is None:continue
                    e=p['race']['evidence'];trade=int(e[0]);teacher=(p['book'],p['side'])
                    for i,j in enumerate(p['event']):
                        hit=self.events.get((trade,int(j)))
                        if hit is None:raise AssertionError(('matured landmark missing',trade,int(j),key))
                        f,side,mask,actual_open,ref=hit
                        assert f==e[1] and (teacher[0]!=0 or (side==teacher[1] and actual_open))
                        out=ref[teacher[1]];indices=np.flatnonzero(out['events']==j);assert len(indices)
                        landmark=int(p['race']['landmark'][i]);prefix_landmarks=np.flatnonzero(np.array(AGES)<=self.source.q['t'][j]-self.source.q['t'][f]);k=int(np.flatnonzero(prefix_landmarks==landmark)[0]);assert out['events'][k]==j
                        np.testing.assert_array_equal(out['basis'][k],p['basis'][i]);rows+=1;lanes.add(key)
                        ident=(trade,teacher,int(j))
                        if ident in checked:continue
                        checked.add(ident)
                        # Re-evaluate the exact original heads on the same
                        # prefix shape using independent matured input matrices.
                        # Never use matured labels, settlement or future scores.
                        keep=p['event']<=j;n=int(keep.sum());assert n==len(out['events'])
                        z=dict(i=np.zeros(n,'i4'),g=p['group'][keep],basis=p['basis'][keep],trace=None if p['trace'] is None else p['trace'][keep],r=np.array([-1],'i4'),off=(p['event'][keep]-f).astype('i4'))
                        np.testing.assert_array_equal(out['basis'],z['basis']);coords+=z['basis'].size
                        if out['reference'] is None:continue
                        ap,sp=self.source.forecasts(z)
                        for name,v in [('actual_hazard',ap),('source_hazard',sp)]:np.testing.assert_array_equal(out['reference'][name],v);coords+=v.size
                        for mode,v in out['reference']['modes'].items():
                            features=_ORIGINAL['feats'](z,mode,ap,sp);scores=_ORIGINAL['policy'](z,mode,ap,sp,self.source.bank.get(mode,{}))
                            np.testing.assert_array_equal(v['features'],features);np.testing.assert_array_equal(v['scores'],scores);coords+=features.size+scores.size
                            max_batch_feature_delta=max(max_batch_feature_delta,float(np.max(np.abs(features-p['features'][mode][keep]))))
                            max_batch_score_delta=max(max_batch_score_delta,float(np.max(np.abs(scores-p['frozen_scores'][mode][keep]))))
                            req=original_requests(z,scores,self.source.gates,mode)
                            batch_req=original_requests(z,p['frozen_scores'][mode][keep],self.source.gates,mode)
                            for role,value in req.items():
                                np.testing.assert_array_equal(v['requests'][role],value)
                                np.testing.assert_array_equal(value,batch_req[role]);requests+=len(value)
        return dict(matured_landmark_comparisons=rows,unique_matured_prefixes=len(checked),exact_prefix_coordinate_comparisons=coords,exact_prefix_request_comparisons=requests,matured_recipient_lanes=len(lanes),max_full_batch_feature_delta=max_batch_feature_delta,max_full_batch_score_delta=max_batch_score_delta)
