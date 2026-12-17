"""Original 4T selected R61 trace and independent native book recipients.
Reference selection is never inferred from unmatched native entries. No fitting.
"""
import ctypes as C
import json
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
import numpy as np
from h06r4c_pretraining import W, ro, sha, original_defs, immutable_npz, H06R4CSource, ptr, freeze
from ordinary_h04_connection import H04Recipients
D=W/'original_h06r_cycle4t/H06R4T'; V=W/'original_v12'; P=D.parent
R99=W/'original_h06r_cycle4p/H06R4P'
L=C.CDLL(str(W/'h06r4t_original_trace.so')); L.scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p];L.scan.restype=None
F=original_defs(V/'research.py',('basis','quality','adv','scorepack','apply'),(),dict(np=np))

def scan(q,fill):
    f=np.ascontiguousarray(fill,'i4');n=len(f)
    if n and (f[0]<1 or f[-1]>=len(q) or np.any(np.diff(f)<0)):raise ValueError('invalid source ordinal')
    dc=np.empty((n,2,80),'f4');x=np.empty((n,60),'f4');g=np.empty(n,'i4')
    if n:L.scan(ptr(q),len(q),ptr(f),n,ptr(dc),ptr(x),ptr(g))
    return dc,x,g

class R61TraceSource(H06R4CSource):
    def __init__(self,raw,month,cutoff):
        super().__init__(raw,month);self.cutoff=int(cutoff)
        if not 1<self.cutoff<=len(self.q):raise ValueError('invalid trace frontier')
        m=self.month;p=D/f'trace_{m}.npz';self.receipt=json.loads((D/f'complete_{m}.json').read_text());assert sha(p)==self.receipt['trace_sha']
        z=immutable_npz(p);f,s,_=self.schedule('R61 broad');np.testing.assert_array_equal(z['f'],f);np.testing.assert_array_equal(z['side'],s)
        count=np.searchsorted(f,self.cutoff); self.z={k:(ro(a[:count]) if k!='threshold' else a) for k,a in z.items()}
        dc,x,event=scan(self.q[:self.cutoff],self.z['f']);event[self.z['population']==0]=0
        np.testing.assert_array_equal(event,self.z['formation']);self.dc=ro(dc);self.x=ro(x)
        self.bases=tuple(ro(F['basis'](dc,x,event,side)) for side in (0,1)) if count else (np.empty((0,161),'f4'),)*2
        self.weights=immutable_npz(V/f'heads_1_{m}.npz') if m>=2 else None
        if m>=2 and count:
            pp=[]
            for side,b in enumerate(self.bases):
                pr=b@self.weights[f'{side}_probe'];local=pr.copy()
                for k in range(4):
                    i=event==k;local[i]=.45*pr[i]+.55*(b[i]@self.weights[f'{side}_local'][k])
                ap=b@self.weights[f'{side}_actual'];vp=np.clip(b@self.weights[f'{side}_virtual'],0,1);pp.append((pr,local,ap,vp))
                np.testing.assert_allclose(np.column_stack([pr,ap,vp]),self.z['predictions'][:,side],rtol=3e-6,atol=3e-6)
            score,prob=F['scorepack'](pp);np.testing.assert_allclose(score,self.z['score'],rtol=3e-6,atol=3e-6);np.testing.assert_allclose(prob,self.z['prob'],rtol=3e-6,atol=3e-6)
            if m>=3:np.testing.assert_array_equal(F['apply'](self.z['base'],score,event,self.z['threshold']),self.z['side'])
            else:np.testing.assert_array_equal(self.z['base'],self.z['side'])
    def at(self,fill,side,cutoff):
        if side not in (0,1) or not 0<cutoff<=self.cutoff:raise ValueError('invalid trace side/frontier')
        if not 0<=fill<cutoff:return None
        z=self.z;j=int(np.searchsorted(z['f'],fill))
        if j==len(z['f']) or z['f'][j]!=fill:return None
        g=int(z['formation'][j]);e=int(z['expert'][j]);th=z['threshold'][g,side];sc=z['score'][j];m=self.month
        return MappingProxyType(dict(month=m,fill=fill,decision=fill-1,ready=fill,side=side,selected_side=int(z['side'][j]),parent_side=int(z['base'][j]),formation=g,population=int(z['population'][j]),directional_change=self.dc[j,side],quote_features=self.x[j],basis=self.bases[side][j],scores=sc,prob=float(z['prob'][j,side]),prediction=z['predictions'][j,side],expert=e,margin=float(z['margin'][j]),side_expert=int(th[0]) if m>=3 else -1,side_threshold=float(th[1]),switch_enabled=m>=3,reference_only=True))
    def read(self,side,cutoff):
        if side not in (0,1) or not 0<cutoff<=self.cutoff:raise ValueError('invalid source frontier')
        for f in self.z['f'][:np.searchsorted(self.z['f'],cutoff)]:yield self.at(int(f),side,cutoff)

class NativeR61Trace:
    def __init__(self,source,receiver):
        self.source=source;self.receiver=receiver;self.cutoff=receiver.cutoff;self.histories={k:[] for k in receiver.histories};self.unmatched={k:0 for k in receiver.histories}
        for f,rows in receiver.byfill.items():
            for key,_,identity,own,peer,ready in rows:
                a=source.at(f,key[1],self.cutoff);b=source.at(f,key[3],self.cutoff) if peer is not None else None
                if a is None:self.unmatched[key]+=1
                assert (a is None)==(b is None) or peer is None
                self.histories[key].append((identity,own,peer,a,b,max(ready,f)))
        for k,v in self.histories.items():v.sort(key=lambda p:(p[-1],int(p[0][1]),int(p[0][0])))
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        return tuple(x for x in self.histories[key] if x[-1]<cutoff)
    def target_inputs(self,key,cutoff):
        for ident,own,peer,a,b,ready in self.read(key,cutoff):
            yield dict(identity=ident,own_trace=a,peer_trace=b,own_evidence=own,peer_evidence=peer,own_signed_cash=int(own[9]),own_objective=(-1 if key[0]==2 else 1)*int(own[9]),peer_signed_cash=None if peer is None else int(peer[9]),peer_objective=None if peer is None else (-1 if key[2]==2 else 1)*int(peer[9]),ready=ready)
    def source_read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        return self.source.read(key[1],cutoff)

def connect_h06r4t_native(lib,h,book,raw,month,cutoff):
    source=R61TraceSource(raw,month,cutoff);receiver=H04Recipients(lib,h,book,cutoff);native=NativeR61Trace(source,receiver)
    return source,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},unmatched={str(k):v for k,v in native.unmatched.items()},source_records=len(source.z['f']),fit_called=False,authority_changed=False)
