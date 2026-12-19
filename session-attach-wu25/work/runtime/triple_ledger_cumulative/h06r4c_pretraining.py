"""Original APEEG 4A / 4C read-only pretraining interface.
Exact original scanner, basis, frozen heads, policy selection and prior-month
populations. Reference simulation is NOT a native Actual outcome. No fits.
"""
from pathlib import Path
import ctypes as C, json, hashlib, zipfile
from collections import Counter
import numpy as np
import pandas as pd
from h04_pretraining import original_defs, immutable_npz, ro, Record, W, H03Source
from h02_reference_connection import freeze
from ordinary_h04_connection import H04Recipients
D=W/'original_h06r_dependencies'; A=next(D.glob('*CYCLE4A*')); B=next(D.glob('*CYCLE2*'))/'H06R2'; R=next(D.glob('*CYCLE1*'))/'H06R'; K=W/'original_h06r_cycle4c'
CONFIGS=('R99 broad','R64 balanced','R61 broad','R120 volume broad')
MODES=('uniform','fib','equalfull','joint'); F,S,N=40,64,19;NA=-1000000000;INF=2147483647
FAMILIES=('apeeg_forecast','apeeg_target','harvest_execution')
P=C.c_void_p;ptr=lambda x:x.ctypes.data
lib=C.CDLL(str(W/'h06r4a_original_grid.so'));lib.make.argtypes=[P,C.c_int];lib.make.restype=P;lib.destroy.argtypes=[P];lib.destroy.restype=None;lib.scan.argtypes=[P,P,P,P,C.c_int,P,P,P,P,P,C.c_int];lib.scan.restype=None
H=original_defs(R/'research.py',('grade','source'),(),dict(np=np,pd=pd,zipfile=zipfile,B=W.parent/'TL_V16_MASK_REPAIR_WORK/archives'))
from types import SimpleNamespace, MappingProxyType
O=original_defs(A/'run.py',('scan','basis','pred','requests','score'),(),dict(np=np,lib=lib,F=F,S=S,A=N,NA=NA,INF=INF,h=SimpleNamespace(**H)))

def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
ORACLE_PINS={'R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip':'4681779bd3be25256c7331090ab366cae56e444e693defbe3cd7655b070f665b','R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip':'335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837'}
def verify_oracle(month):
    n=next(k for k in ORACLE_PINS if k.startswith('R9_JAN' if month==1 else 'R9_FEB'))
    assert sha(H['B']/n)==ORACLE_PINS[n]
def gaps(q):return np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')]
def scan(e,f,s,r,labels=True):
    if labels:return O['scan'](e,f,s,r)
    f,s,r=[np.ascontiguousarray(v,dtype=k) for v,k in zip((f,s,r),('i4','i1','i4'))];n=len(f);x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i4');g=np.full((n,S),-1,'i1');dummy=np.zeros(1,'i4');lib.scan(e,ptr(f),ptr(s),ptr(r),n,ptr(x),ptr(o),ptr(g),ptr(dummy),ptr(dummy),0);return x,o,g,None,None

class H06R4CSource:
    def __init__(self,raw,month):
        from received_quote_input import ReceivedQuoteInput, verify_model_assets
        self.month=int(month);self.received_only=isinstance(raw,ReceivedQuoteInput)
        if self.received_only:
            self.raw=None;self.q=raw.view(self.month)
            verify_model_assets(A,month,[f"gates_{month}.json"]+([f"models_{month}.npz"] if month>1 else []))
        else:
            self.raw=Path(raw);self.month=int(month);self.q=np.memmap(raw,freeze.Q,'r');pins={Path(n).name:h for h,n in (line.split() for line in (W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128/audit/RAW_QUOTES.sha256').read_text().splitlines())};assert sha(self.raw)==pins[f'month{month:02}.bin']
        self.models=immutable_npz(A/f'models_{month}.npz') if month>1 else {};self.gates=json.loads((A/f'gates_{month}.json').read_text())
    def schedule(self,name):
        if self.received_only:raise PermissionError("historical trade membership is not a received-session input")
        a=freeze.load_entries(self.month,name);f=np.asarray(a['fill_ordinal'],'i4');s=np.asarray(a['side'],'i1');q=self.q
        assert np.array_equal(q['t'][f],a['fill_ms']) and np.array_equal(q['a'][f],a['fill_ask_cents']) and np.array_equal(q['b'][f],a['fill_bid_cents'])
        r=immutable_npz(B/f'decisions_{self.month}.npz')[name+'_reference'].astype('i4');assert len(f)==len(r);return f,s,r
    def sample(self,origin='R99 broad'):
        f,s,r=self.schedule(origin);ci=CONFIGS.index(origin);idx=np.sort(np.random.default_rng(8300+self.month if ci==0 else 7300+100*ci+self.month).choice(len(f),min(5500 if ci==0 else 2500,len(f)),False))
        with np.load(A/f'decisions_{self.month}.npz') as z:np.testing.assert_array_equal(idx,z[origin+'_sample_index'])
        return idx,f[idx],s[idx],r[idx]
    def fit_data(self,decision_month):
        if decision_month!=self.month+1 or not 2<=decision_month<=9:raise ValueError('original earlier-month fit only')
        idx,f,s,r=self.sample();q=self.q;e=lib.make(ptr(q),len(q));assert e
        try:d=scan(e,f,s,r)
        finally:lib.destroy(e)
        days=q['t'][f]//86400000;ud=np.unique(days);split=int(ud[int(len(ud)*.65)]*86400000);rv,rk,_=H['grade'](q,gaps(q),f,s,r)
        return f,s,r,d,rv,rk,split
    def original_fit_inputs(self,decision_month,data=None):
        f,s,r,d,rv,rk,split=self.fit_data(decision_month) if data is None else data
        if decision_month!=self.month+1:raise ValueError('wrong fold')
        x,o,g,v,rr=d;mask=self.q['t'][f]+30000<split
        for mode in MODES:
            acts=np.r_[0,1:10] if mode in ('uniform','equalfull') else np.r_[0,10:19]
            for k in range(6):
                ii,jj=np.where(mask[:,None]&(g==k)&(o>0));ii,jj=ii[::2],jj[::2];z=O['basis'](x[ii,jj],mode);yy=v[ii,jj];ref=rv[ii];refok=rk[ii]
                for a in acts:
                    good=(yy[:,0]!=NA)&(refok if a==0 else yy[:,a]!=NA)
                    if a==0:y=np.clip(yy[good,0]-ref[good],-2000,2000).astype('f4')
                    else:
                        dif=yy[good,a]-yy[good,0];y=np.column_stack([np.clip(dif,-2000,2000),yy[good,a]>0,np.minimum(np.maximum(0,-dif),2000)]).astype('f4')
                    n=len(y);yield dict(mode=mode,group=k,action=int(a),x=ro(z[good]),y=ro(y),ridge_diagonal=max(10,n*.003),enabled=n>=100,fill=ro(f[ii[good]]),event=ro(f[ii[good]]+o[ii[good],jj[good]]),split_ms=split)
    def original_memory_inputs(self,decision_month,data=None):
        if decision_month!=self.month+1:raise ValueError('wrong memory fold')
        f,s,r,d,rv,rk,split=self.fit_data(decision_month) if data is None else data;x,o,g,v,rr=d;mask=self.q['t'][f]+30000<split
        for k in range(6):
            for t in range(6):
                i,j=np.where(mask[:,None]&(g==k)&(np.minimum(5,(x[:,:,1]*6).astype('i4'))==t)&(v[:,:,0]!=NA)&rk[:,None]);actual=rv[i];now=v[i,j,0];best=v[i,j].max(1);good=(best>0)&(best>actual)
                yield dict(group=k,age=t,actual=ro(actual),now=ro(now),superior_positive=ro(best[good]),superior_actual=ro(actual[good]),fill=ro(f[i]),split_ms=split)
    def calibration_inputs(self,decision_month,data=None):
        if decision_month!=self.month+1:raise ValueError('wrong calibration fold')
        f,s,r,d,rv,rk,split=self.fit_data(decision_month) if data is None else data;q=self.q;gap=gaps(q);cal=q['t'][f]>=split;models=immutable_npz(A/f'models_{decision_month}.npz')
        for mode in MODES:
            p=O['pred'](d,models[mode],mode)
            for role in ('harvest','survive','runner','recover','joint'):
                for usemem in ([False,True] if mode=='joint' else [False]):
                    name=f'{mode}_{role}'+('_memory' if usemem else '')
                    for t in (0,10,25,50,100):
                        req=O['requests'](r,d,p,mode,t,role,models['memory'] if usemem else None);sc=[O['score'](q,gap,f[cal],s[cal],r[cal],req[cal],lat) for lat in (0,250)];yield dict(month=decision_month,policy=name,threshold=t,delta_nominal=sc[0]['delta_cents'],delta_stress=sc[1]['delta_cents'],lost_known=max(z['lost_known'] for z in sc),changed=int((req[cal]!=r[cal]).sum()))
    def replay(self,origin,cutoff,sink,anchors=None):
        if not 1<cutoff<=len(self.q):raise ValueError('invalid APEEG source frontier')
        q=self.q[:cutoff];stats=Counter();source=origin=='source';chosen=None if anchors is None else frozenset(map(int,anchors))
        if source:
            verify_oracle(self.month)
            f,s=H['source'](self.month,self.q);idx=np.sort(np.random.default_rng(900+self.month).choice(len(f),min(2500,len(f)),False));f,s=f[idx],s[idx];r=np.full(len(f),-1,'i4');ix=idx
        else:
            f,s,r=self.schedule(origin);ix=np.arange(len(f));arch=immutable_npz(K/f'decisions_{self.month}.npz')[origin];assert len(arch)==len(f)
        eligible=f<cutoff-1;f,s,r,ix=f[eligible],s[eligible],r[eligible],ix[eligible];gap=gaps(q);e=lib.make(ptr(q),len(q));assert e
        try:
            for start in range(0,len(f),256):
                ff,ss,rr,ids=(v[start:start+256] for v in (f,s,r,ix));front=np.searchsorted(q['t'],q['t'][ff]+30000,side='right');mature=front<cutoff
                # Exact original 4C feature-only inference; no action-label array allocated.
                if not source:
                    t=self.gates.get('fib_harvest',1e9);out=rr.copy()
                    if t<1e8:
                        dd=scan(e,ff,ss,rr,False);p=O['pred'](dd,self.models['fib'],'fib');out=O['requests'](rr,dd,p,'fib',t,'harvest')
                    np.testing.assert_array_equal(out[mature],arch[ids[mature]]);stats['archived_harvest_decisions']+=int(mature.sum())
                else:out=rr
                keep=np.ones(len(ff),bool) if chosen is None else np.isin(ff,list(chosen))
                if not keep.any():continue
                ff,ss,rr,ids,front,mature,out=(v[keep] for v in (ff,ss,rr,ids,front,mature,out));d=scan(e,ff,ss,rr);x,o,g,v,rq=d
                predictions={mode:O['pred'](d,self.models[mode],mode) for mode in MODES} if self.month>1 and not source else {}
                def emit(family,i,event,ready,features,labels,extra,ident):
                    assert int(ff[i])<event<=ready<cutoff
                    stats[family]+=1;sink(Record(family,origin,self.month,int(ff[i]),int(ss[i]),event,ready,ro(np.asarray(ident,'i8')),ro(np.asarray(features)),ro(np.asarray(labels)),ro(np.asarray(extra))))
                for i,j in zip(*np.where(o>0)):
                    event=int(ff[i])+int(o[i,j]);ident=[ids[i],ff[i],ss[i],event,j,g[i,j]]
                    if predictions:emit('apeeg_forecast',i,event,event,x[i,j],np.stack([predictions[m][i,j] for m in MODES]),np.empty(0,'i4'),ident)
                    if mature[i]:emit('apeeg_target',i,event,int(front[i]),x[i,j],v[i,j],rq[i,j],ident)
                if not source:
                    for lat in (0,250,500,1000):
                        bv,bk,be=H['grade'](q,gap,ff,ss,rr,lat);cv,ck,ce=H['grade'](q,gap,ff,ss,out,lat)
                        for i in np.flatnonzero(mature):
                            # Unknown value explicitly masked, no synthetic realized cash.
                            emit('harvest_execution',i,int(front[i]),int(front[i]),np.empty(0,'f4'),[bv[i] if bk[i] else NA,cv[i] if ck[i] else NA,int(bk[i]),int(ck[i])],[rr[i],out[i],be[i],ce[i],lat],[ids[i],ff[i],ss[i],lat])
        finally:lib.destroy(e)
        return dict(stats)

def connect_h06r4c_native(lib,h,book,raw,month,cutoff,witness_limit=None,delivery_sink=None,source_sink=None):
    source=H06R4CSource(raw,month);receiver=H04Recipients(lib,h,book,cutoff,witness_limit,delivery_sink);receiver.source_sink=source_sink
    anchors=set(receiver.byfill);stats={origin:source.replay(origin,cutoff,receiver.receive,anchors) for origin in CONFIGS};stats['source']=source.replay('source',cutoff,receiver.receive)
    receiver.native_grid=NativeAPEEG(source,receiver,cutoff)
    result=receiver.receipt();result['source_scenarios']=stats;result['native_book_grid_lanes']={str(k):len(v) for k,v in receiver.native_grid.histories.items()};return source,receiver,result

class NativeAPEEG:
    """Independent native side-grid learner inputs; never rewrite the original reference fit.

    Native book outcomes provide the economic comparator, while action cash is
    the original grid's independently observed causal counterfactual. No forced
    original reference-request marker is invented for a native virtual path.
    Only events strictly before the corresponding native exit and full strict
    30-second witness are eligible; later events remain source reference only.
    """
    def __init__(self,source,receiver,cutoff):
        self.source=source;self.receiver=receiver;self.cutoff=cutoff;self.histories={k:[] for k in receiver.histories};self.cache={}
        q=source.q[:cutoff];gap=gaps(q);e=lib.make(ptr(q),len(q));assert e
        try:
            for f,rows in receiver.byfill.items():
                front=int(np.searchsorted(q['t'],q['t'][f]+30000,side='right'))
                if front>=cutoff or gap[front]!=gap[f]:continue
                sides=sorted({int(x[3][5]) for x in rows}|{int(x[4][5]) for x in rows if x[4] is not None})
                fs=np.full(len(sides),f,'i4');ss=np.asarray(sides,'i1');rr=np.full(len(sides),-1,'i4');x,o,g,v,req=scan(e,fs,ss,rr)
                # Every recipient's and peer's own independent geometry and cash.
                def packet(ev):
                    k=(int(ev[0]),int(ev[4]),int(ev[5]));cached=self.cache.get(k)
                    if cached is not None:return cached
                    j=sides.index(int(ev[5]));events=f+o[j];valid=(o[j]>0)&(events<int(ev[10]))&(events<int(ev[8]));ii=np.flatnonzero(valid)
                    # All known grid actions are executable from the original quote path;
                    # no generated labels for unknown actions, no use of opposite actual.
                    for a in range(N):
                        mask=v[j,ii,a]!=NA;end=f+req[j,ii[mask],a]+1
                        assert np.all(end<front) and np.all(end>=f+2)
                        cash=q['b'][end].astype('i8')-int(q['a'][f])-2 if ev[5]==0 else int(q['b'][f])-q['a'][end].astype('i8')-2
                        np.testing.assert_array_equal(cash,v[j,ii[mask],a])
                    result=dict(evidence=ev,features=ro(x[j,ii]),state=ro(g[j,ii]),events=ro(events[ii]),cash=ro(v[j,ii]),requests=ro(req[j,ii]),ready=max(front,int(ev[8]),int(ev[10])))
                    result=MappingProxyType(result);self.cache[k]=result;return result
                for key,i,identity,own,peer,ready in rows:
                    a=packet(own);b=packet(peer) if peer is not None else None;available=max(ready,a['ready'],b['ready'] if b else -1)
                    assert available<cutoff;self.histories[key].append((identity,a,b,available))
        finally:lib.destroy(e)
    def read(self,key,frontier):
        if key not in self.histories or not 0<frontier<=self.cutoff:raise ValueError('wrong native recipient/frontier')
        return tuple(r for r in self.histories[key] if r[3]<frontier)
    def fit_arguments(self,key,frontier,peer=False):
        """Original ridge basis and action-target geometry for the independent
        book-side history. Native chronological eligibility is enforced by the
        caller frontier. Historical 4A sample/fit contract remains separate.
        """
        rows=self.read(key,frontier);packets=[r[2 if peer else 1] for r in rows if r[2 if peer else 1] is not None]
        packets.sort(key=lambda p:(int(p['evidence'][1]),int(p['evidence'][0])))
        if len({int(p['evidence'][0]) for p in packets})!=len(packets):raise ValueError('duplicate native book anchor')
        if not packets:return
        x=np.concatenate([p['features'] for p in packets]);g=np.concatenate([p['state'] for p in packets]);v=np.concatenate([p['cash'] for p in packets]);ref=np.concatenate([np.full(len(p['state']),p['evidence'][9],'i8') for p in packets]);event=np.concatenate([p['events'] for p in packets]);book=key[2 if peer else 0];side=key[3 if peer else 1]
        assert all(p['evidence'][4]==book and p['evidence'][5]==side for p in packets)
        for mode in MODES:
            acts=np.r_[0,1:10] if mode in ('uniform','equalfull') else np.r_[0,10:19]
            for group in range(side*3,side*3+3):
                ii=np.flatnonzero(g==group)[::2];z=O['basis'](x[ii],mode);yy=v[ii]
                for a in acts:
                    good=(yy[:,0]!=NA)&(yy[:,a]!=NA);r=ref[ii[good]]
                    if a==0:y=np.clip(yy[good,0]-r,-2000,2000).astype('f4')
                    else:
                        dif=yy[good,a]-yy[good,0];y=np.column_stack([np.clip(dif,-2000,2000),yy[good,a]>0,np.minimum(np.maximum(0,-dif),2000)]).astype('f4')
                    yield dict(recipient=key,book=book,side=side,peer=peer,mode=mode,group=group,action=int(a),x=ro(z[good]),y=ro(y),signed_book_cash=ro(r),book_objective=ro(-r if book==2 else r),event=ro(event[ii[good]]),ridge_diagonal=max(10,len(y)*.003),enabled=len(y)>=100)
