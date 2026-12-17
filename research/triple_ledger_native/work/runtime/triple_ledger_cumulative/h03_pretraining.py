"""Original H03 competing lifecycle, refine and forensic source interfaces.
All source simulation labels are immutable references. Native book evidence is
bound independently. No original fit, table accumulation or trading authority.
"""
from pathlib import Path
from dataclasses import dataclass
from collections import defaultdict,Counter
import ctypes as C,hashlib,json,zipfile
import numpy as np
import pandas as pd
from h02_reference_connection import freeze,SCHEDULES,W
from v12_book_inputs import api,ptr,ro,P,I,L
from r99_r61_ordinary_consumers import LANES
D=W/'original_h03';T=720*32;K=12;F=14;NA=np.iinfo('i4').min
EVENT=C.CFUNCTYPE(None,C.POINTER(C.c_int32),C.POINTER(C.c_double),C.POINTER(C.c_int32),C.POINTER(C.c_double),C.POINTER(C.c_int32))
TARGET=C.CFUNCTYPE(None,C.POINTER(C.c_int32),C.POINTER(C.c_int32),C.POINTER(C.c_double))
MEMORY=C.CFUNCTYPE(None,C.POINTER(C.c_int32),C.POINTER(C.c_double))
REFINE_TARGET=C.CFUNCTYPE(None,C.POINTER(C.c_int32),C.POINTER(C.c_float),C.POINTER(C.c_float))
REFINE_EVENT=C.CFUNCTYPE(None,C.POINTER(C.c_int32),C.POINTER(C.c_float),C.POINTER(C.c_float),C.POINTER(C.c_int8))
FAMILIES=('competing_forecast','competing_target','own_policy_memory','refine_forecast','refine_target','forensic')
@dataclass(frozen=True)
class Record:
    family:str
    origin:str
    month:int
    fill:int
    side:int
    event:int
    ready:int
    identity:np.ndarray
    features:np.ndarray
    labels:np.ndarray
    extra:np.ndarray

def readonly(p,n):return ro(np.ctypeslib.as_array(p,shape=(n,)))

def mark(q,u,side,j):
    return int(q['b'][u])-q['a'][j].astype('i8')-2 if side else q['b'][j].astype('i8')-int(q['a'][u])-2

class H03Source:
    def __init__(self,raw,month,oracle_dir=None):
        self.month=int(month);self.q=np.memmap(raw,freeze.Q,'r');self.oracle_dir=Path(oracle_dir or W.parent/'TL_V16_MASK_REPAIR_WORK/archives')
        self.deps=json.loads((D/'dependencies.json').read_text());expected=next(r['hash'] for r in self.deps if r.get('name','').endswith(f'month{self.month:02}.bin'))
        self.sha=hashlib.sha256(memoryview(self.q)).hexdigest();assert self.sha==expected
        self.r99=self.schedule('R99 broad');self._source=None
        self.lib=C.CDLL(str(W/'h03_competing_readonly.so'));self.refine_lib=C.CDLL(str(W/'h03_refine_readonly.so'));self.forensic_lib=C.CDLL(str(W/'h03_forensic_readonly.so'))
        assert api(self.lib,'size',[])()==4*T*F
        if self.month==1:self.p=ro(np.zeros(4*T*F,'f8'));self.sp=self.p
        else:
            with np.load(D/f'tables_{self.month-1}.npz',allow_pickle=False) as z:self.p=ro(z['r99']);self.sp=ro(z['source'])
        assert self.p.shape==self.sp.shape==(4*T*F,) and self.p.dtype==self.sp.dtype==np.dtype('f8')
        with np.load(D/f'refine_model_{self.month}.npz',allow_pickle=False) as z:self.co,self.en,self.threshold=map(ro,(z['coef'],z['enabled'],z['threshold']))
        assert self.co.shape==(6,7,44) and self.en.shape==(6,7) and self.threshold.shape==(5,2,3)
        with np.load(D/'h01_dependency'/f'selective_decisions_{self.month:02}.npz',allow_pickle=False) as z:self.reference=ro(z['ridge_joint_request']);self.timer=ro(z['timer28_request'])
        assert len(self.reference)==len(self.timer)==len(self.r99[0])
    def schedule(self,name):
        a=freeze.load_entries(self.month,name);f=ro(a['fill_ordinal'].astype('i4'));s=ro(a['side'].astype('i1'));q=self.q
        assert np.array_equal(q['t'][f],a['fill_ms']) and np.array_equal(q['b'][f],a['fill_bid_cents']) and np.array_equal(q['a'][f],a['fill_ask_cents'])
        return f,s
    def source_anchors(self):
        if self._source is not None:return self._source
        pin=next(r for r in self.deps if 'archive' in r and r['archive'].startswith('R9_JAN' if self.month==1 else 'R9_FEB_SEP'))
        zp=self.oracle_dir/pin['archive'];assert hashlib.file_digest(open(zp,'rb'),'sha256').hexdigest()==pin['sha256']
        with zipfile.ZipFile(zp) as z:
            n=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (self.month==1 or f'months/2026-{self.month:02}/' in x))
            a=pd.read_csv(z.open(n),usecols=['entry_quote_ordinal','entry_time_msc','entry_bid_usd','entry_ask_usd','side'])
        f=a.entry_quote_ordinal.to_numpy()-1;s=(a.side=='SELL').to_numpy().astype('i1');q=self.q
        assert np.array_equal(q['t'][f],a.entry_time_msc) and np.array_equal(q['b'][f],np.rint(a.entry_bid_usd*100)) and np.array_equal(q['a'][f],np.rint(a.entry_ask_usd*100))
        order=np.argsort(f,kind='stable');self._source=ro(f[order].astype('i4')),ro(s[order]);return self._source
    def _prefix(self,f,s,c):
        if not 1<c<=len(self.q):raise ValueError('invalid quote frontier')
        n=np.searchsorted(f,c-1);return f[:n],s[:n]
    def competing(self,origin,c,sink,anchors=None):
        source=origin=='source';f,s=self._prefix(*(self.source_anchors() if source else self.schedule(origin)),c);q=self.q[:c];req=np.empty((len(f),K),'i2');meta=np.empty((len(f),4),'i4');errors=[];counts=Counter();delivered=Counter();last={};sample=source or origin=='R99 broad';anchors=None if anchors is None else frozenset(anchors)
        def check(i,u,side,j,ready):
            assert f[i]==u and s[i]==side and u<j<=ready<c
        def send(family,u,side,j,ready,m,x,y,e):
            counts[family]+=1
            if anchors is not None and u not in anchors:return
            sink(Record(family,origin,self.month,u,side,j,ready,m,x,y,e));delivered[family]+=1
        @EVENT
        def event(mp,xp,kp,pp,ap):
            if errors:return
            try:
                m=readonly(mp,10);i,u,side,j=map(int,m[:4]);check(i,u,side,j,j)
                # Original source-transfer rows only teach the original tables.
                # Their forecasts are not additional native trading offers.
                if source:return
                x=readonly(xp,32);k=readonly(kp,4);p=readonly(pp,50);a=readonly(ap,12)
                assert np.isfinite(x).all() and np.isfinite(p).all() and np.all((k>=0)&(k<T))
                send('competing_forecast',u,side,j,j,m,x,p,ro(np.r_[k,a]))
            except Exception as ex:errors.append(ex)
        @TARGET
        def target(mp,kp,yp):
            if errors:return
            try:
                m=readonly(mp,12);i,u,side,j,ready,base,r3,r8,step,st,bkt,first=map(int,m);check(i,u,side,j,ready)
                assert sample and i%4==0 and bkt==(q['t'][j]-q['t'][u])//500 and bkt>last.get(i,-1);last[i]=bkt
                k=readonly(kp,4);y=readonly(yp,14);assert np.all((k>=0)&(k<T)) and np.isfinite(y).all()
                assert ready==int(np.searchsorted(q['t'],q['t'][u]+30000,side='right'))
                basecash=int(mark(q,u,side,base+1));d=int(mark(q,u,side,j+1))-basecash
                assert y[0]==1 and y[1]==d and y[2]==d*d and y[11]==(d>0)
                assert not (y[3] and y[4]) and not (y[5] and y[6])
                for r,vi,ni in [(r3,7,9),(r8,8,10)]:
                    if y[ni]:assert y[vi]==int(mark(q,u,side,r+1))-basecash
                if y[13]:assert y[12]==int(mark(q,u,side,step+1))-int(mark(q,u,side,j+1))
                send('source_transfer_target' if source else 'competing_target',u,side,j,ready,m,k,y,ro(np.empty(0,'i4')))
            except Exception as ex:errors.append(ex)
        @MEMORY
        def memory(mp,xp):
            if errors:return
            try:
                m=readonly(mp,10);u,side,j,witness,ready,policy,key,at,actual,perfect=map(int,m)
                assert not source and u<j<witness<=ready<c and 0<=policy<3 and 0<=key<T and side in (0,1)
                x=readonly(xp,8);assert np.isfinite(x).all() and np.all(x[[0,1,4,5]]>=0)
                send('own_policy_memory',u,side,j,ready,m,x,ro(m[7:]),ro(np.array([policy,key],'i4')))
            except Exception as ex:errors.append(ex)
        fn=self.lib.observe_h03;fn.argtypes=[P,I,P,P,I,P,P,P,P,I,I,EVENT,TARGET,MEMORY];fn.restype=None
        fn(ptr(q),c,ptr(f),ptr(s),len(f),ptr(self.p),ptr(self.sp),ptr(req),ptr(meta),int(sample),int(not source),EVENT() if source else event,target,MEMORY() if source else memory)
        if errors:raise RuntimeError('H03 original competing observer') from errors[0]
        checks=0
        if not source:
            complete=q['t'][f]+30000<q['t'][-1]
            with np.load(D/f'decisions_{self.month}.npz',allow_pickle=False) as z:np.testing.assert_array_equal(req[complete],z[origin][:len(f)][complete]);checks=int(complete.sum())*K
        return dict(origin=origin,entries=len(f),source_counts=dict(counts),delivered=dict(delivered),archived_decision_checks=checks,fit_called=False)
    def refine_partitions(self,decision_month):
        if decision_month!=self.month+1 or decision_month>9:raise ValueError('original earlier-month refine partition')
        f,s=self.r99;days=self.q['t'][f]//86400000;ds=np.unique(days);split=int(ds[max(1,int(len(ds)*.65))]*86400000)
        tr=np.flatnonzero(self.q['t'][f]<split-30000)[::4];cal=np.flatnonzero(self.q['t'][f]>=split)[::2];assert len(tr) and len(cal) and self.q['t'][f[tr]].max()<split-30000<=split<=self.q['t'][f[cal]].min()
        return ro(tr),ro(cal),split
    def original_fit_inputs(self,family,decision_month):
        """Original table / ridge and calibration argument bindings, never invoke fit.
        Source tables may teach subsequent month only, retaining original populations.
        """
        if decision_month!=self.month+1:raise ValueError('same/future-month source not allowed')
        if family in ('competing','source_transfer'):
            f,s=self.r99 if family=='competing' else self.source_anchors()
            return dict(source_month=self.month,decision_month=decision_month,q=self.q,f=f,s=s,prior=self.p,source=self.sp,train=1,usememory=int(family=='competing'),table_width=4*T*F,source_file=str(D/'engine.cpp'))
        if family!='refine':raise ValueError('unknown original family')
        tr,cal,split=self.refine_partitions(decision_month);f,s=self.r99
        return dict(source_month=self.month,decision_month=decision_month,q=self.q,train_indices=tr,calibration_indices=cal,train_f=ro(f[tr]),train_s=ro(s[tr]),train_ref=ro(self.reference[tr]),cal_f=ro(f[cal]),cal_s=ro(s[cal]),cal_ref=ro(self.reference[cal]),split_ms=split,feature_width=44,target_width=7,regularization='max(12,N*.0005), intercept .01; minimum 200; original refine.py',thresholds=(0,.05,.10,.20,.35,.60),source_file=str(D/'refine.py'))
    @staticmethod
    def _refine_requests(cand,ref,s,threshold):
        save={};early=[];delay=[];names=['economic','risk','ordered','hold500','hold2000'];ix=np.arange(len(ref))
        for k in range(5):
            by=[]
            for st in range(3):
                aa=threshold[k,s,st];col=cand[ix,k,st,np.maximum(aa,0)];col=np.where(aa>=0,col,-1).astype('i2');by.append(col)
                if k==2:save['ordered_'+['initial','reclaim','positive'][st]]=np.where(col!=-1,col,ref).astype('i2')
            z=np.stack(by,axis=1)
            if k<3:
                out=np.min(np.where(z>0,z,32767),axis=1);out=np.where(out!=32767,out,ref).astype('i2');early.append(out);save[names[k]]=out
            else:
                has=(z!=-1).any(1);out=np.where(has,z[ix,(z!=-1).argmax(1)],ref).astype('i2');delay.append(out);save[names[k]]=out
        for k in range(2):save['ordered_plus_'+names[k+3]]=np.where(early[2]!=ref,early[2],delay[k]).astype('i2')
        return save
    def refine_forecasts(self,c,sink,anchors=None):
        f,s=self._prefix(*self.r99,c);q=self.q[:c];ref=self.reference[:len(f)];errors=[];nrow=delivered=0;anchors=None if anchors is None else frozenset(anchors)
        @REFINE_EVENT
        def cb(mp,xp,yp,ep):
            nonlocal nrow,delivered
            if errors:return
            try:
                m=readonly(mp,9);i,u,sd,j,g,rn,age,v,h=map(int,m);assert f[i]==u and s[i]==sd and u<j<c and g//3==sd and age==q['t'][j]-q['t'][u]
                nrow+=1
                if anchors is not None and u not in anchors:return
                x=readonly(xp,44);y=readonly(yp,7);en=readonly(ep,7);assert np.isfinite(x).all() and np.isfinite(y).all()
                sink(Record('refine_forecast','R99 broad',self.month,u,sd,j,j,m,x,y,en));delivered+=1
            except Exception as ex:errors.append(ex)
        cand=np.empty((len(f),5,3,6),'i2');fn=self.refine_lib.observe_refine_events;fn.argtypes=[P,I,P,P,P,I,P,P,P,REFINE_EVENT];fn.restype=None
        fn(ptr(q),c,ptr(f),ptr(s),ptr(ref),len(f),ptr(self.co),ptr(self.en),ptr(cand),cb)
        if errors:raise RuntimeError('H03 refine forecast') from errors[0]
        save=self._refine_requests(cand,ref,s,self.threshold);complete=q['t'][f]+30000<q['t'][-1]
        with np.load(D/f'refine_decisions_{self.month}.npz',allow_pickle=False) as z:
            for k,v in save.items():np.testing.assert_array_equal(v[complete],z[k][:len(f)][complete])
        return dict(family='refine_forecast',source_records=nrow,delivered=delivered,archived_decision_checks=int(complete.sum())*len(save),fit_called=False)
    def refine_targets(self,c,sink,anchors=None,verify_original=False):
        # Source September has no original October fit; keep its source records
        # available via original collect on authorization, not an invented fold.
        if self.month>=9:return dict(family='refine_target',source_records=0,delivered=0,no_original_next_fold=True,fit_called=False)
        tr,cal,split=self.refine_partitions(self.month+1);f0,s0=self.r99;idx=tr[f0[tr]<c-1];f=ro(f0[idx]);s=ro(s0[idx]);r=ro(self.reference[idx]);q=self.q[:c];errors=[];nrow=delivered=0;anchors=None if anchors is None else frozenset(anchors);audit=[]
        @REFINE_TARGET
        def cb(mp,xp,yp):
            nonlocal nrow,delivered
            if errors:return
            try:
                m=readonly(mp,8);i,u,sd,j,ready,ref,g,kind=map(int,m);assert f[i]==u and s[i]==sd and u<j<=ref<ready<c and g//3==sd and q['t'][u]<split-30000
                x=readonly(xp,44);y=readonly(yp,7);assert np.isfinite(x).all() and np.isfinite(y).all() and np.all(y[:5]==-99999 if kind else y[5:]==-99999)
                nrow+=1
                if verify_original:audit.append((x,y,g,kind,int(q['t'][u])))
                if anchors is not None and u not in anchors:return
                sink(Record('refine_target','R99 broad',self.month,u,sd,j,ready,m,x,y,ro(np.array([idx[i],split],'i8'))));delivered+=1
            except Exception as ex:errors.append(ex)
        fn=self.refine_lib.observe_refine_targets;fn.argtypes=[P,I,P,P,P,I,REFINE_TARGET];fn.restype=I
        count=fn(ptr(q),c,ptr(f),ptr(s),ptr(r),len(f),cb)
        if errors:raise RuntimeError('H03 refine source targets') from errors[0]
        assert count==nrow
        if verify_original:
            # The original collect is a label extractor, not a learner/fit.
            orig=C.CDLL(str(D/'refine.so'));cap=len(f)*43;x=np.empty((cap,44),'f4');y=np.empty((cap,7),'f4');g=np.empty(cap,'i1');k=np.empty(cap,'i1');ts=np.empty(cap,'i8')
            got=api(orig,'collect',[P,I,P,P,P,I,P,P,P,P,P,I])(ptr(q),c,ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(y),ptr(g),ptr(k),ptr(ts),cap);assert got==nrow and got<cap
            if got:
                np.testing.assert_array_equal(x[:got],np.array([a[0] for a in audit]));np.testing.assert_array_equal(y[:got],np.array([a[1] for a in audit]));np.testing.assert_array_equal(g[:got],[a[2] for a in audit]);np.testing.assert_array_equal(k[:got],[a[3] for a in audit]);np.testing.assert_array_equal(ts[:got],[a[4] for a in audit])
        return dict(family='refine_target',source_records=nrow,delivered=delivered,original_collect_matches=nrow if verify_original else None,fit_called=False)
    def forensic(self,origin,c,sink,anchors=None):
        f,s=self._prefix(*(self.source_anchors() if origin=='source' else self.r99),c);q=self.q[:c];x=np.empty((len(f),56),'i4');fn=self.forensic_lib.scan;fn.argtypes=[P,I,P,P,I,P];fn.restype=None;fn(ptr(q),c,ptr(f),ptr(s),len(f),ptr(x));strict=x[:,0]==1;n=0;checks=0;anchors=None if anchors is None else frozenset(anchors)
        for i in np.flatnonzero(strict):
            u,sd=int(f[i]),int(s[i]);ready=int(np.searchsorted(q['t'],q['t'][u]+30000,'right'));assert u+1<ready<c
            path=mark(q,u,sd,slice(u+1,ready));assert x[i,1]==path.max();checks+=1
            if anchors is not None and u not in anchors:continue
            sink(Record('source_forensic' if origin=='source' else 'forensic',origin,self.month,u,sd,u,ready,ro(np.array([i,u,sd,ready],'i4')),ro(np.empty(0,'f4')),ro(x[i]),ro(np.empty(0,'i4'))));n+=1
        return dict(family='source_forensic' if origin=='source' else 'forensic',entries=len(f),strict=int(strict.sum()),unknown=int((~strict).sum()),delivered=n,strict_peak_checks=checks,fit_called=False)
