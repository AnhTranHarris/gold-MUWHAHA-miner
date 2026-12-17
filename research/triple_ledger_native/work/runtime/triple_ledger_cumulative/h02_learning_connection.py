"""H02 original pretraining input and strict native recipient interface.
Original source (R99 every third entry, first eligible event/500 ms) and
Triple Ledger book outcomes are different populations. No fit is callable here.
No retrospective source result can enter an actual settlement or grant authority.
"""
from pathlib import Path
from dataclasses import dataclass
from collections import defaultdict
import ctypes as C
import numpy as np
from h02_reference_connection import H02Reference,VARIANTS,freeze,W
from v12_book_inputs import api,ptr,ro,P,I,L
from r99_r61_ordinary_consumers import LANES
TARGET_CB=C.CFUNCTYPE(None,C.POINTER(C.c_int32),C.POINTER(C.c_double),C.POINTER(C.c_int32),C.POINTER(C.c_double))
HEADS={'grid':('base','fib','equal','proxy','dual'), 'probability':('base','fib','equal','proxy','actual','virtual','joint')}
STAT_NAMES={'grid':('n','sum','sq','win','loss'), 'probability':('n','sum','sq','win','loss','recovery','extension','adverse')}
T=2*3*5*6*4*64
@dataclass(frozen=True)
class SourceTarget:
    month:int
    variant:str
    identity:np.ndarray
    features:np.ndarray
    cells:np.ndarray
    contributions:np.ndarray
    @property
    def ready(self):return int(self.identity[12])
@dataclass(frozen=True)
class RecipientTarget:
    lane:tuple
    native_identity:np.ndarray
    own:np.ndarray
    peer:object
    reference:SourceTarget
    # Native targets stay distinct from original H02 timer-relative teaching.
    # The native outcome itself contains availability, cash, timing, persistence,
    # and independent path extrema; never fill an opposite-side Actual outcome.
    @property
    def ready(self):return max(self.reference.ready,int(self.own[8]),int(self.own[10]),int(self.peer[8]) if self.peer is not None else -1,int(self.peer[10]) if self.peer is not None else -1)
class H02Targets(H02Reference):
    def collect(self,variant,cutoff,sink,anchors=None):
        if not 1<cutoff<=len(self.q):raise ValueError('invalid observed frontier')
        # Original learner uses ONLY the R99 schedule; no subset selection before i%3.
        cells,_,k,table_name,decision_name=VARIANTS[variant]
        lib=C.CDLL(str(W/f'h02_{variant}_targets.so'));n=api(lib,'tablesize',[])()
        table=np.load(W/'original_h02'/f'{table_name}_{self.month-1}.npz',allow_pickle=False)['table'] if self.month>1 else np.zeros(n,'f8')
        assert table.shape==(n,) and table.dtype==np.dtype('f8') and n==cells*T*len(STAT_NAMES[variant])
        a=freeze.load_entries(self.month,'R99 broad');ix=int(np.searchsorted(a['fill_ordinal'],cutoff-1));f=np.ascontiguousarray(a['fill_ordinal'][:ix],'i4');s=np.ascontiguousarray(a['side'][:ix],'i1')
        q=self.q[:cutoff];req=np.empty((ix,k),'i2');meta=np.empty((ix,4),'i4');errs=[];nrow=0;delivered=0;last={};anchors=None if anchors is None else frozenset(map(int,anchors))
        @TARGET_CB
        def cb(mp,xp,kp,yp):
            nonlocal nrow,delivered
            if errs:return
            try:
                m=np.ctypeslib.as_array(mp,shape=(13,));i,u,side,j,nextq,base,bexit,end,witness,gap,strict,bucket,ready=map(int,m)
                assert i%3==0 and i<ix and f[i]==u and s[i]==side and u<j<nextq<=end<cutoff and bexit==base+1<=end and ready<cutoff
                assert bucket==(q['t'][j]-q['t'][u])//500 and bucket>last.get(i,-1);last[i]=bucket
                assert ready==(witness if variant=='probability' else max(bexit,nextq))
                if variant=='probability':assert strict and witness<cutoff
                nrow+=1
                if anchors is not None and u not in anchors:return
                x=ro(np.ctypeslib.as_array(xp,shape=(18,)));c=ro(np.ctypeslib.as_array(kp,shape=(cells,)));y=ro(np.ctypeslib.as_array(yp,shape=(8,))[:len(STAT_NAMES[variant])]);assert np.all((c>=0)&(c<T)) and np.isfinite(x).all()
                mark=lambda t: int(q['b'][u])-q['a'][t].astype('i8')-2 if side else q['b'][t].astype('i8')-int(q['a'][u])-2
                cash=int(mark(nextq));d=cash-int(mark(bexit));expected=[1,d,d*d,d>0,cash<=-200]
                if variant=='probability':
                    path=mark(slice(nextq,end+1));expected += [path.max()>0,path.max()>=x[1]+20,path.min()<=x[0]-100]
                np.testing.assert_array_equal(y,expected)
                sink(SourceTarget(self.month,variant,ro(m),x,c,y));delivered+=1
            except Exception as exc:errs.append(exc)
        fn=lib.observe_targets;fn.argtypes=[P,I,P,P,I,P,P,P,TARGET_CB];fn.restype=None
        fn(ptr(q),cutoff,ptr(f),ptr(s),ix,ptr(table),ptr(req),ptr(meta),cb)
        if errs:raise RuntimeError('H02 original target extraction') from errs[0]
        complete=q['t'][f]+30000<q['t'][-1]
        with np.load(W/'original_h02'/f'{decision_name}_{self.month}.npz',allow_pickle=False) as z:np.testing.assert_array_equal(req[complete],z['R99 broad'][:ix][complete])
        return dict(variant=variant,month=self.month,eligible_rows=nrow,delivered_rows=delivered,archived_decision_checks=int(complete.sum())*k,fit_called=False)
    def original_fit_inputs(self,variant,decision_month):
        """Original callable's complete prior-month population, previous table,
        widths and train flag. Merely returns arguments; never calls run or fits.
        Source month m can teach m+1 and never a same-month decision.
        """
        if decision_month!=self.month+1:raise ValueError('original previous-month contract')
        cells,_,k,name,_=VARIANTS[variant]
        a=freeze.load_entries(self.month,'R99 broad');f=ro(a['fill_ordinal']);s=ro(a['side'])
        n=cells*T*len(STAT_NAMES[variant]);table=ro(np.load(W/'original_h02'/f'{name}_{self.month-1}.npz',allow_pickle=False)['table']) if self.month>1 else ro(np.zeros(n,'f8'))
        assert table.shape==(n,)
        # output buffers are intentionally not allocated and the mutating original
        # routine is not exposed to the connection-only driver.
        return dict(source_month=self.month,decision_month=decision_month,q=self.q,f=f,s=s,prev=table,table_width=n,request_width=k,metadata_width=4,train=1,original_source=str(W/'original_h02'/('grid.cpp' if variant=='grid' else 'probability.cpp')),stat_columns=STAT_NAMES[variant])
class H02LearningRecipients:
    def __init__(self,month,targets):
        self.month=month;by=defaultdict(list)
        for r in targets:
            if r.month!=month:raise ValueError('mixed source months')
            by[int(r.identity[1])].append(r)
        self.source={k:tuple(v) for k,v in by.items()};self.histories={key:[] for key in LANES}
    def read(self,key,frontier):
        if key not in self.histories:raise ValueError('unknown specialist lane')
        return tuple(x for x in self.histories[key] if x.ready<frontier)
    def connect(self,lib,h,book,cutoff,witness_limit=None):
        count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);m=np.empty(14,'i8');hh=np.empty(300,'f8');p=np.empty(24,'f8');r1=np.empty(134,'f4');rejected=0
        for key in LANES:
            seen=set()
            for k in range(count(h,*key)):
                if not lane(h,*key,k,cutoff,ptr(m),ptr(hh),ptr(p),ptr(r1)):continue
                fill=int(m[1]);rows=self.source.get(fill,())
                if not rows:continue
                packet=book.read(*key,k,cutoff)
                if packet is None:continue
                own,peer=packet
                own=getattr(own,'evidence',own);peer=getattr(peer,'evidence',peer) if peer is not None else None
                assert tuple(own[4:6])==key[:2] and own[0]==m[0] and own[1]==fill
                if key[2]>=0:assert peer is not None and tuple(peer[4:6])==key[2:] and peer[0]==m[0] and peer[1]==fill
                for row in rows:
                    if row.ready>=cutoff:continue
                    identity=(k,row.variant,int(row.identity[0]),int(row.identity[3]))
                    if identity in seen:continue
                    seen.add(identity)
                    if witness_limit is not None and sum(x.reference.variant==row.variant for x in self.histories[key])>=witness_limit:continue
                    item=RecipientTarget(key,ro(m),ro(own),ro(peer) if peer is not None else None,row)
                    assert item.ready<cutoff
                    self.histories[key].append(item)
                    assert not any(v is item for v in self.read(key,item.ready));rejected+=1
                if witness_limit is not None and all(sum(x.reference.variant==v for x in self.histories[key])>=witness_limit for v in VARIANTS):break
        return dict(lanes={str(key):{v:sum(x.reference.variant==v for x in rows) for v in VARIANTS} for key,rows in self.histories.items()},deliveries=sum(map(len,self.histories.values())),premature_reads_rejected=rejected,fit_called=False,authority_changed=False)
