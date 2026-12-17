"""4Q original competing first passage: original source populations, independent
native book paths, and deterministic 4R sample inputs. No fit or authority.
"""
from h06r4p_pretraining import TraceSource, P4, W
from h06r4c_pretraining import H06R4CSource, K, CONFIGS, NA, ro, sha, immutable_npz, original_defs, gaps, verify_oracle, ptr
from h06r4j_pretraining import S
from ordinary_h04_connection import H04Recipients
from types import MappingProxyType
import ctypes as C
import numpy as np
import pandas as pd
import json
Q4=P4.parent/'H06R4Q'; P=C.c_void_p
L=C.CDLL(str(W/'h06r4q_original_race.so'));L.scan.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P,P,C.c_int];L.scan.restype=None
A,F,K3=7,12,3
AGES=(1000,3000,5000,10000,15000,20000,25000);SCALES=(50,100,200);LAT=(0,250,1000)
ORIGINS=('source',)+CONFIGS
O=original_defs(Q4/'run.py',('scan','verify','aggregate'),('COLS',),dict(np=np,L=L,ptr=ptr,A=A,F=F,K=K3,NA=NA,AGES=AGES,SCALES=SCALES,LAT=LAT))
scan=O['scan']
class RaceSource(H06R4CSource):
    def __init__(self,raw,month,trace=None):
        super().__init__(raw,month);self.trace=trace or TraceSource(raw,month);self.gap=gaps(self.q);self._populations={}
    def population(self,origin):
        if origin in self._populations:return self._populations[origin]
        q=self.q
        if origin=='source':
            verify_oracle(self.month);f,s,e=S['ledger'](self.month,q);valid=(e>f+1)&(q['t'][e]-q['t'][f]<=30000)&(self.gap[e]==self.gap[f]);total=len(f);f,s,r=f[valid],s[valid],e[valid]-f[valid]-1;kind=np.zeros(len(f),'i1')
        elif origin in CONFIGS:
            f,s,_=self.schedule(origin);r=immutable_npz(W/'original_h06r_cycle4c'/f'decisions_{self.month}.npz')[origin].astype('i4');assert len(r)==len(f);total=0;kind=self.trace.kind() if origin=='R99 broad' else np.zeros(len(f),'i1')
        else:raise ValueError('invalid original source population')
        self._populations[origin]=(ro(f),ro(s),ro(r),ro(kind),total);return self._populations[origin]
    def blocks(self,origin,cutoff=None,indices=None):
        """Full original source population, optional original deterministic sample.
        All labels require a received quote after the 30-second deadline.
        Event features may be observed earlier; labels are not exposed then.
        """
        f,s,r,kind,_=self.population(origin);n=len(f);ix=np.arange(n,dtype='i4') if indices is None else np.asarray(indices,'i4');cutoff=len(self.q) if cutoff is None else int(cutoff)
        if not 1<cutoff<=len(self.q):raise ValueError('invalid source frontier')
        q=self.q[:cutoff];gap=self.gap[:cutoff];ix=ix[f[ix]<cutoff];front=np.searchsorted(q['t'],q['t'][f[ix]]+30000,side='right');keep=front<cutoff;ix,front=ix[keep],front[keep]
        for lo in range(0,len(ix),2048):
            j=ix[lo:lo+2048];ready=front[lo:lo+2048];x,o,y=scan(q,gap,f[j],s[j],r[j]);yield MappingProxyType({k:ro(v) for k,v in dict(f=f[j],s=s[j],r=r[j],kind=kind[j],ix=j,x=x,o=o,y=y,ready=ready).items()})
    def sample(self,origin):
        """Original 4Q/4R seed, per-schedule sample size, original source order.
        Preserve all historical samples including terminal unknown outcomes for
        exact historical reproduction, not a causal native history read.
        """
        f,s,r,kind,_=self.population(origin);n=6000 if origin=='R99 broad' else 2000;ix=np.sort(np.random.default_rng(45100+self.month+100*ORIGINS.index(origin)).choice(len(f),min(n,len(f)),False));x,o,y=scan(self.q,self.gap,f[ix],s[ix],r[ix]);return MappingProxyType({k:ro(v) for k,v in dict(f=f[ix],s=s[ix],r=r[ix],kind=kind[ix],ix=ix,x=x,o=o,y=y).items()})
    def full_atlas(self):
        """Reproduce original full-month descriptive aggregate and scalar/prefix QA."""
        allrows=[];qa=[];q=self.q;gap=self.gap
        for origin in ORIGINS:
            f,s,r,kind,total=self.population(origin);rows=[];events=0;checks=prefix=0
            for lo in range(0,len(f),10000):
                sl=slice(lo,min(lo+10000,len(f)));x,o,y=scan(q,gap,f[sl],s[sl],r[sl]);rows+=O['aggregate'](x,o,y,s[sl],kind[sl]);events+=int((o>0).sum())
                if lo==0:checks,prefix=O['verify'](q,gap,f[sl],s[sl],r[sl],x,o,y)
            z=pd.DataFrame(rows,columns=O['COLS']).groupby(O['COLS'][:6],as_index=False).sum();z.insert(0,'config',origin);z.insert(0,'month',self.month);allrows.append(z);qa.append(dict(month=self.month,config=origin,paths=len(f),events=events,labels=checks,prefix=prefix,ledger_rows=total));print(qa[-1],flush=True)
        pd.testing.assert_frame_equal(pd.concat(allrows,ignore_index=True),pd.read_csv(Q4/f'atlas_{self.month}.csv'),check_dtype=False);pd.testing.assert_frame_equal(pd.DataFrame(qa),pd.read_csv(Q4/f'qa_{self.month}.csv'),check_dtype=False)
        return dict(month=self.month,atlas_rows=sum(len(z) for z in allrows),qa=qa,paths=sum(z['paths'] for z in qa),events=sum(z['events'] for z in qa),labels=sum(z['labels'] for z in qa),prefix=sum(z['prefix'] for z in qa))
class NativeRace:
    def __init__(self,source,receiver,actual_requests):
        self.source=source;self.receiver=receiver;self.cutoff=receiver.cutoff;self.histories={k:[] for k in receiver.histories};self.missing={k:0 for k in self.histories};self.cache={}
        q=source.q[:self.cutoff];gap=source.gap[:self.cutoff];self.actual_requests=dict(actual_requests)
        def packet(ev):
            ident=(int(ev[0]),int(ev[4]),int(ev[5]));f=int(ev[1]);b,s=ident[1:];ex=int(ev[10]);front=int(np.searchsorted(q['t'],q['t'][f]+30000,side='right'));ready=max(front,int(ev[8]),ex)
            if ident in self.cache:return self.cache[ident]
            # Actual exact recorded request, not a synthetic exit-1 proxy;
            # virtual paths have no real order, use their own extremum boundary.
            stop=self.actual_requests.get(ident[0]) if b==0 else ex
            if stop is None or not f<stop<=ex<front or front>=self.cutoff or ready>=self.cutoff:
                self.cache[ident]=None;return None
            if b!=0 and gap[front]!=gap[f]:raise ValueError('virtual strict coverage mismatch')
            v=int(q['b'][f])-int(q['a'][ex])-2 if s else int(q['b'][ex])-int(q['a'][f])-2;assert v==int(ev[9])
            x,o,y=scan(q,gap,np.array([f],'i4'),np.array([s],'i1'),np.array([stop-f],'i4'));k=np.flatnonzero(o[0]>0)
            if not len(k):self.cache[ident]=None;return None
            event=f+o[0,k];assert np.all(event<stop) and np.all(event<ready)
            obj=MappingProxyType(dict(evidence=ev,features=ro(x[0,k]),event=ro(event),landmark=ro(k),labels=ro(y[0,k]),signed_cash=v,objective=-v if b==2 else v,exit=ex,boundary=stop,boundary_is_actual_request=b==0,ready=ready))
            self.cache[ident]=obj;return obj
        for f,rows in receiver.byfill.items():
            for key,i,identity,own,peer,ready in rows:
                a=packet(own);b=packet(peer) if peer is not None else None
                if a is None or (peer is not None and b is None):self.missing[key]+=1;continue
                ready=max(ready,a['ready'],b['ready'] if b else -1);assert ready<self.cutoff
                self.histories[key].append((identity,a,b,ready))
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid race lane/frontier')
        return tuple(r for r in self.histories[key] if r[3]<cutoff)
    def target_inputs(self,key,cutoff):
        for identity,a,b,ready in self.read(key,cutoff):yield dict(identity=identity,own=a,peer=b,ready=ready)
    def source_read(self,key,origin,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid source recipient/frontier')
        # Reference side is kept separately, not relabeled as the recipient side.
        return self.source.blocks(origin,cutoff)
def connect_h06r4q_native(lib,h,book,raw,month,cutoff,execution_receipts,trace=None):
    source=RaceSource(raw,month,trace);receiver=H04Recipients(lib,h,book,cutoff);requests={}
    # Native trade id is scheduled row index (hg41 Actual.id). Exact native receipt.
    for f,rows in receiver.byfill.items():
        for _,_,_,own,peer,_ in rows:
            for ev in (own,peer):
                if ev is not None and ev[4]==0:
                    i=int(ev[0]);r=execution_receipts[i];assert r[0]==1 and r[1]==ev[10] and r[5]==ev[9]*ev[12]
                    if f<r[2]<=r[1]:requests[i]=int(r[2])
    native=NativeRace(source,receiver,requests)
    return source,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},unavailable_native={str(k):v for k,v in native.missing.items()},fit_called=False,authority_changed=False)
