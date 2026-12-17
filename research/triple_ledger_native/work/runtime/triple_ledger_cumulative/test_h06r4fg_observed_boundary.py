"""Targeted regression of the discovered 4F shape defect and 4G recipient transport.
Real pinned quote prefix, original source-oracle anchor fixture; NOT an ordinary
protected account replay, and not an actual ledger result or training exercise.
"""
import json,ctypes as C
from types import SimpleNamespace
import numpy as np
from h06r4f_sequence_connection import W,SequenceEvent,FrozenSequence,cash,api,P,I,NA,fold_bindings
from h06r4f_runtime_shape_connection import SequenceReceiver
from h06r4g_incremental_connection import IncrementalEvent,IncrementalReceiver,H,freeze,ptr,gaps
from h06r4b_native_folds import untrained_states
from h06r4u_pretraining import f4
raw=W.parent/'tl_range05_scratch/raw/month02.bin';full=np.memmap(raw,freeze.Q,'r');q=full[:30000];gap=gaps(q)
f,s,e=f4.ledger(2,full);keep=(f>50)&(e<len(q)-500)&(e>f+10);ix=np.flatnonzero(keep);ix=ix[(q['t'][e[ix]]-q['t'][f[ix]]<=28000)&(gap[e[ix]]==gap[f[ix]])]
# Choose both directions from exact source anchors, preserving order and endpoints.
ix=np.sort(np.concatenate([ix[s[ix]==side][:3] for side in (0,1)]));f=np.ascontiguousarray(f[ix],'i4');s=np.ascontiguousarray(s[ix],'i1');r=np.ascontiguousarray(e[ix]-f-1,'i4');assert len(f)==6
lib=C.CDLL(str(W/'h06r4f_observer_probe.so'));h=api(lib,'create_probe',[],P)();live=SequenceEvent(lib,h,q,2,len(q));g=IncrementalEvent(lib,h,raw,2,len(q),states=tuple(untrained_states(2)))
try:
    assert api(lib,'run_probe',[P,P,I,P,P,P,I])(h,ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f)),g.error
    assert g.error is None,g.error
    ev=live.finish();cache={}
    for trade,fill in enumerate(f):
        for side in (0,1):
            path=live.paths[trade,side];last=int(path[3]);js=np.arange(fill+2,last+1);vs=np.array([cash(q,fill,j,side) for j in js])
            for book in (0,1,2):
                if book==0 and side!=s[trade]:continue
                end=int(fill+r[trade]+1) if book==0 else int(js[np.argmax(vs) if book==1 else np.argmin(vs)])
                ref=end-fill-1;ident=(trade,book,side);grades=[H['grade'](q[:last+1],gap[:last+1],np.array([fill],'i4'),np.array([side],'i1'),np.array([ref],'i4'),lat) for lat in (0,250,1000)]
                cache[ident]=dict(identity=ident,book=book,side=side,fill=int(fill),ready=last+1,requests={'reference':np.array([ref],'i4')},grades={'reference':dict(zip(('cash','known','exit'),[np.array([a[j][0] for a in grades]) for j in range(3)]))},observed_signed_cash=cash(q,fill,end,side) if book==0 else None,observed_exit=end if book==0 else None)
    class Parent:
        cutoff=len(q)
        def origin_rows(self,lane,origin,cutoff):return [p for p in self.cache.values() if (p['book'],p['side'])==(lane[:2] if origin=='own' else lane[2:]) and p['ready']<cutoff]
    parent=Parent();parent.cache=cache
    a=SequenceReceiver(parent,live,g.surface_states);ar=a.consume();b=FrozenSequence(2);count=0
    for lane in a.lanes.values():
        if len(lane['times']):
            # Original source callable now receives exactly one-dimensional terminal and oracle arrays.
            out=b.requests(lane['data'],lane['own'][0]);count+=sum(len(v) for k,v in out.items() if k.endswith('_shadow'))
            fold_bindings(lane,int(q['t'][0]+30000),int(q['t'][-1]+1))
    assert count>0 and ar['nonempty']==54
    c=IncrementalReceiver(parent,g,g.surface_states);cr=c.consume();assert cr['nonempty']==54 and cr['events']>0
    assert all(np.all(z['known_latencies'].all(1)==z['data']['known']) for z in c.lanes.values())
    out=dict(status='PASS_REAL_QUOTE_SOURCE_ANCHOR_BOUNDARY_FIXTURE',native_observer=ev,sequence=ar,original_frozen_requests=count,incremental=cr,fit_called=False,authority_changed=False,ordinary_protected_replay=False)
    print(json.dumps(out));(W/'h06r4fg_observed_boundary_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
finally:
    g.close();api(lib,'free_probe',[P],None)(h)
