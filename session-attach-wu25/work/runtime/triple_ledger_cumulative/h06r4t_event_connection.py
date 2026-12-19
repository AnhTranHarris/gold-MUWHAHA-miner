"""4T original R61 selected-trace capture at actual native fills.
Original source membership is reference-only. Unmatched fills have measured
features, never fabricated population or fitted scores. No fitting/authority.
"""
import ctypes as C
from collections import Counter
from types import MappingProxyType
import numpy as np
from h06r4t_pretraining import R61TraceSource,NativeR61Trace,H04Recipients,F,W,ro,ptr,scan
from r99_r61_ordinary_consumers import LANES
from h06r4r_event_consumer import api
P=C.c_void_p; I=C.c_int
CB=C.CFUNCTYPE(I,I,I,I)
S=C.CDLL(str(W/'h06r4t_incremental_trace.so'))
make=api(S,'h06r4t_stream_new',[],P)
free=api(S,'h06r4t_stream_free',[P],None)
step=api(S,'h06r4t_stream_step',[P,P,I,P,P,P])
class Scanner:
    def __init__(self):self.h=make();assert self.h
    def observed(self,q,fill):
        assert 1<=fill<len(q)
        dc=np.empty((1,2,80),'f4');x=np.empty((1,60),'f4');g=np.empty(1,'i4')
        assert step(self.h,ptr(q),fill,ptr(dc),ptr(x),ptr(g))
        return dc,x,g
    def close(self):
        if self.h:free(self.h);self.h=None

def observed_reference(source,dc,x,reason,fill):
    """Native read of original frozen selected trace; actual side is not parent."""
    z=source.z;j=int(np.searchsorted(z['f'],fill))
    if j==len(z['f']) or int(z['f'][j])!=fill:return None
    g=reason.copy();g[0]=0 if z['population'][j]==0 else g[0]
    assert g[0]==z['formation'][j]
    bases=[F['basis'](dc,x,g,s) for s in (0,1)]
    np.testing.assert_array_equal(dc[0],source.dc[j]);np.testing.assert_array_equal(x[0],source.x[j])
    for s,b in enumerate(bases):np.testing.assert_array_equal(b[0],source.bases[s][j])
    m=source.month;parent=z['base'][j:j+1];pred=np.full((2,9),np.nan,'f4');score=np.full(4,np.nan,'f4');prob=np.full(2,np.nan,'f4');margin=np.float32(np.nan);selected=parent[0]
    if m>=2:
        pp=[];w=source.weights
        for s,b in enumerate(bases):
            pr=b@w[f'{s}_probe'];local=.45*pr+.55*(b@w[f'{s}_local'][g[0]])
            ap=b@w[f'{s}_actual'];vp=np.clip(b@w[f'{s}_virtual'],0,1)
            pred[s]=np.column_stack([pr,ap,vp])[0];pp.append((pr,local,ap,vp))
        sc,pb=F['scorepack'](pp);score=sc[0];prob=pb[0]
        if m>=3:
            selected=F['apply'](parent,sc,g,z['threshold'])[0]
            ex=int(z['threshold'][g[0],parent[0],0]);margin=np.float32(score[ex]*(1-2*int(parent[0]))-z['threshold'][g[0],parent[0],1])
    assert selected==z['side'][j],('R61 event decision mismatch',m,fill)
    # Same declared original source numerical precision. No threshold changes.
    for k,v in [('predictions',pred),('score',score),('prob',prob),('margin',margin)]:np.testing.assert_allclose(v,z[k][j],atol=3e-6,rtol=3e-6,equal_nan=True)
    return dict(index=j,dc=ro(dc[0]),x=ro(x[0]),bases=tuple(ro(b[0]) for b in bases),predictions=ro(pred),score=ro(score),prob=ro(prob),margin=margin,selected_side=int(selected))

class EventSource:
    """Keep source reference schedule; replace matched native rows by actual
    event-derived frozen inference, for direct 4V projection consumption."""
    def __init__(self,source,records):
        self.original=source;self.records=records;self.z=dict(source.z)
        for key in ('predictions','score','prob','margin'):
            a=source.z[key].copy()
            for v in records.values():
                if v is not None:a[v['index']]=v[key]
            self.z[key]=ro(a)
    def __getattr__(self,name):return getattr(self.original,name)
    def at(self,fill,side,cutoff):
        ref=self.original.at(fill,side,cutoff)
        if fill not in self.records or ref is None:return ref
        v=self.records[fill];assert v is not None
        return MappingProxyType(dict(ref,directional_change=v['dc'][side],quote_features=v['x'],basis=v['bases'][side],scores=v['score'],prob=float(v['prob'][side]),prediction=v['predictions'][side],margin=float(v['margin']),observation_provenance='native_fill_event'))
    def read(self,side,cutoff):
        if side not in (0,1) or not 0<cutoff<=self.cutoff:raise ValueError('invalid frontier')
        for f in self.z['f'][:np.searchsorted(self.z['f'],cutoff)]:yield self.at(int(f),side,cutoff)

class EventNativeR61Trace(NativeR61Trace):
    def event_target_inputs(self,key,cutoff):
        for row in self.target_inputs(key,cutoff):
            packets=[]
            for origin,e,teacher in [('own',row['own_evidence'],key[:2]),('peer',row['peer_evidence'],key[2:])]:
                if e is None:packets.append(None);continue
                trade=int(e[0]);packet=self.fill_observations[trade][teacher]
                assert (key,origin) in self.fill_routes[trade][2] and packet['ready']<row['ready']<cutoff
                packets.append(packet)
            yield MappingProxyType(dict(row,own_observed=packets[0],peer_observed=packets[1]))

class R61FillConsumer:
    def __init__(self,lib,h,raw,month,cutoff,received=None):
        self.lib=lib;self.h=h;self.source=R61TraceSource(raw,month,cutoff) if received is None else received;self.scan=Scanner();self.records={};self.trades={};self.observations={};self.lanes=Counter();self.error=None;self.last=-1;self.coordinates=0
        self.cb=CB(self._fill);assert api(lib,'hg_h06r4t_fill_bind',[P,CB])(h,self.cb)
    def _fill(self,trade,fill,actual):
        try:
            assert self.last<=fill<self.source.cutoff and trade not in self.trades and actual in (0,1)
            self.last=fill;dc,x,g=self.scan.observed(self.source.q[:fill+1],fill)
            v=self.source.observe(dc,x,g,fill) if getattr(self.source,"received_only",False) else observed_reference(self.source,dc,x,g,fill);self.records[fill]=v
            # Actual only on genuinely admitted side. Virtual sides are observations,
            # not outcomes, and receive no future extrema or settlement here.
            avail={(0,actual),(1,0),(1,1),(2,0),(2,1)};delivered=set()
            for key in LANES:
                if key[:2] not in avail:continue
                for origin,teacher in [('own',key[:2]),('peer',key[2:])]:
                    if teacher in avail:
                        self.lanes[key,origin]+=1;delivered.add((key,origin))
            # Persist one independent observed packet per eligible book-side;
            # recipient routing is explicit; all packets share only immutable quote evidence.
            self.observations[trade]={teacher:MappingProxyType(dict(trade=trade,fill=fill,decision=fill-1,ready=fill,teacher=teacher,dc=ro(dc[0,teacher[1]].copy()),quote_features=ro(x[0].copy()),formation_reason=int(g[0]),reference_matched=v is not None,reference_side=None if v is None else v['selected_side'])) for teacher in avail}
            self.trades[trade]=(fill,actual,delivered)
            self.coordinates+=dc.size+x.size+(sum(b.size for b in v['bases']) if v is not None else 0)
            return 1
        except Exception as e:
            self.error=repr(e)
            if getattr(self.source,"received_only",False):
                import traceback;traceback.print_exc()
            return 0
    def connect(self,book,cutoff):
        native=api(self.lib,'hg_h06r4t_fill_count',[P],C.c_int64)(self.h);assert self.error is None and native==len(self.trades)
        source=EventSource(self.source,self.records);receiver=H04Recipients(self.lib,self.h,book,cutoff);rec=EventNativeR61Trace(source,receiver)
        checked=matched=unmatched=0
        for key in rec.histories:
            for row in rec.target_inputs(key,cutoff):
                for origin,trace,e in [('own',row['own_trace'],row['own_evidence']),('peer',row['peer_trace'],row['peer_evidence'])]:
                    if e is None:continue
                    trade=int(e[0]);f,actual,deliveries=self.trades[trade];assert f==int(e[1]) and (key,origin) in deliveries and f<row['ready']
                    if trace is None:assert self.records[f] is None;unmatched+=1
                    else:assert trace['observation_provenance']=='native_fill_event';matched+=1
                    packet=self.observations[trade][key[:2] if origin=='own' else key[2:]]
                    assert packet['fill']==f and packet['ready']<row['ready'] and tuple(e[4:6])==packet['teacher']
                    if trace is not None:
                        np.testing.assert_array_equal(packet['dc'],trace['directional_change']);np.testing.assert_array_equal(packet['quote_features'],trace['quote_features'])
                    checked+=1
        rec.fill_observations=MappingProxyType(self.observations)
        rec.fill_routes=MappingProxyType(self.trades)
        self.scan.close()
        return source,rec,dict(native_fill_callbacks=native,source_matched_fills=sum(v is not None for v in self.records.values()),source_unmatched_fills=sum(v is None for v in self.records.values()),recipient_lanes=len({k for k,o in self.lanes}),recipient_origins=len(self.lanes),recipient_deliveries=sum(self.lanes.values()),matured_links=checked,matched_matured_links=matched,unmatched_matured_links=unmatched,observed_coordinates=self.coordinates,missing_required_fills=0,fit_called=False,authority_changed=False)

def verify_downstream(source,ledger):
    """Verify 4V consumes event-derived R61 projection (including R99 fallback)."""
    from h06r4v_pretraining import native_trace_projections
    checks=matched=0
    for p in ledger.cache.values():
        if p is None:continue
        f=p['fill'];s=p['side'];v=source.records[f]
        if v is None:assert p['r61_projection'] is None;continue
        r=p['r61_projection'];assert r is not None
        np.testing.assert_array_equal(r[3:5],np.nan_to_num(v['prob'],nan=0,posinf=1,neginf=-1));assert r[5]==np.nan_to_num(v['score'][0],nan=0,posinf=1,neginf=-1);assert r[6]==np.nan_to_num(v['score'][3],nan=0,posinf=1,neginf=-1);assert r[7]==np.nan_to_num(v['predictions'][s,8],nan=0,posinf=1,neginf=-1)
        checks+=5;matched+=1
    return dict(downstream_4v_event_projection_paths=matched,downstream_projection_coordinates=checks)
