"""R145 ordinary native full-candidate reader and pretraining consumer.
Retain original 972-state renewal forecasts and source relative routes; no
new fits, calibration updates, or order authority. Actual settlements never
stand in for unexecuted alternatives. Each virtual teacher has its own path.
"""
import ctypes as C, inspect
from dataclasses import dataclass
import numpy as np
from v12_book_inputs import api,ptr,ro,P,I,L
from v21_source import WIDTH,POLICIES,TARGETS
from r145_source_connection import R145Source
from r132_native_connection import strict_stage_path,observed_stage0_target
from v9_source import load
from r132_source_connection import ROOT
CB=C.CFUNCTYPE(I,I,I,I,I,I,I,P,P,P,P,P,P,P,P)
TARGET=C.CFUNCTYPE(I,P,P)

@dataclass(frozen=True)
class PriorAdmissionForecast:
    month:int; book:int; recipient:tuple; ids:np.ndarray; decision_ms:np.ndarray; fit_through_ms:tuple; model_sha256:tuple; scores:np.ndarray; domain:str='book_out_of_fit'

class R145Runtime:
    def __init__(self,lib,h,q,month,ref,cb,target):
        if not h or hasattr(lib,'hg_aovl_v6_enable_source_state_replay'):raise ValueError('ordinary engine required')
        self.lib=lib;self.h=h;self.q=q;self.month=month;self.source=R145Source();self.ref=ref;self.callbacks=(cb,target)
        self.thresholds=tuple(self.source.threshold(month,mode) for mode in (0,1))
        for mode in (0,1):np.testing.assert_equal(self.thresholds[mode],ref.rc[month,mode].loc['R145_full_compete','buy'])
        if not api(lib,'hg_aovl_v21_bind',[P,CB,TARGET])(h,cb,target):raise RuntimeError('mandatory R145/V21 bind failed')
        self.count=api(lib,'hg_aovl_v21_count',[P,I,I,I,I]);self.read=api(lib,'hg_aovl_v21_read',[P,I,I,I,I,I,L,P,P,P,P,P,P]);self.book=api(lib,'hg_v5_parent_book',[P,I,I,I,I,L,P]);self.dlcount=api(lib,'dl41_count',[P]);self.dlread=api(lib,'dl41_read',[P,P,I])
    def capture(self,cutoff):
        q=self.q;h=self.h
        if not 0<cutoff<len(q):raise ValueError('frontier')
        meta=np.empty(9,'i8');x=np.empty(WIDTH,'f8');o=np.empty(2*POLICIES,'i4');pr=np.empty(POLICIES,'f4');y=np.empty(TARGETS,'f4');p=np.empty(2,'i4');source={};lanes={};early=0
        # Source inputs include every candidate, not only admitted or traded rows.
        def get(key,i):
            args=(h,*key,i)
            if not self.read(*args,cutoff,ptr(meta),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p)):return None
            if meta[3]!=0:return None # R145 is the original-stage admission mechanism; R146 remains separate.
            ident=int(meta[0]);assert meta[1]==ident and meta[2]==ident+1 and meta[7]==self.month
            return args,ident,tuple(map(ro,(meta,x,o,pr,y,p)))
        for i in range(self.count(h,0,0,-2,0)):
            v=get((0,0,-2,0),i)
            if v is None:continue
            args,ident,data=v;assert ident not in source;source[ident]=data
            assert not self.read(*args,ident,ptr(meta),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
        if not source:raise ValueError('no original-stage source candidates')
        known={a for a,r in source.items() if 0<=r[0][4]<cutoff}
        for b in range(3):
            for s in range(2):
                # Verify source events reach each of the six specialist input lanes.
                seen=set()
                for i in range(self.count(h,b,s,-2,0)):
                    v=get((b,s,-2,0),i)
                    if v is not None:seen.add(v[1]);assert all(np.array_equal(a,c,equal_nan=True) for a,c in zip(source[v[1]],v[2]))
                assert seen==set(source)
                for t in (-1,*[j for j in range(3) if j!=b]):
                    for ts in ([0] if t<0 else (0,1)):
                        key=(b,s,t,ts);seen=set()
                        for i in range(self.count(h,*key)):
                            v=get(key,i)
                            if v is None:continue
                            args,ident,data=v;assert ident not in seen;seen.add(ident);assert all(np.array_equal(a,c,equal_nan=True) for a,c in zip(source[ident],data));ready=int(data[0][4]);assert 0<=ready<cutoff
                            assert not self.read(*args,ready,ptr(meta),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
                        assert seen==known;lanes[key]=seen
        ids=np.array(sorted(source),'i8');rows=[source[int(i)] for i in ids];m=np.stack([r[0] for r in rows]);frame=np.stack([r[1] for r in rows]);offer=np.stack([r[2] for r in rows]);label=np.stack([r[4] for r in rows]);parent=np.stack([r[5] for r in rows]).astype('i1');N=len(ids);eligible=m[:,8]>0;ready=m[:,4];f=m[:,2];score=frame[:,584:590].astype('f4').reshape(N,3,2)[:,2];state=frame[:,590].astype('i4');assert np.isfinite(score).all() and np.all((state>=0)&(state<972));d=np.tile(ids.astype('i4'),(3,1));el=np.zeros((3,N),'u1');el[0]=eligible
        source_routes=[]
        for mode in (0,1):
            expected=self.source.offer(parent[:,mode],score,eligible,self.thresholds[mode]);np.testing.assert_array_equal(expected[0],offer[:,19*mode+16]);r,k=self.source.route(q,d,el,expected);np.testing.assert_array_equal(r,offer[:,POLICIES+19*mode+16]);assert np.all(k[r>=0]==0);source_routes.append(int((r>=0).sum()))
        # Independent strict trajectories, not the source reference labels.
        cash=np.zeros((2,N,2),'i8');valid=np.zeros(N,bool);maturity=np.full(N,-1,'i8')
        for i in range(N):
            if not 0<=ready[i]<cutoff:continue
            path=strict_stage_path(q,int(f[i]),cutoff,eligible[i],ready[i])
            if path is not None:cash[:,i],maturity[i]=path;valid[i]=True
        A=np.zeros((self.dlcount(h),23),'i8');assert self.dlread(h,ptr(A),len(A));byfill={int(a[0]):j for j,a in enumerate(A)};actual={};native_checks=0
        for i,fill in enumerate(f):
            trade=byfill.get(int(fill))
            if trade is None:continue
            for b in range(3):
                for s in range(2):
                    e=np.zeros(36,'i8');hor=0 if b==0 else 2
                    if not self.book(h,trade,b,s,hor,cutoff,ptr(e)):continue
                    assert e[1]==fill and e[4]==b and e[5]==s and e[8]<cutoff and e[10]<cutoff
                    if b==0:
                        assert s==A[trade,2] and e[9]==A[trade,8];observed_stage0_target(e,int(fill),s,cutoff);actual[i,s]=ro(e)
                    elif valid[i]:assert e[9]==cash[b-1,i,s];native_checks+=1
        full_len=len(np.memmap(self.source.raw/f'month{self.month:02}.bin',q.dtype,'r'));embargo=q['t'][f]<q['t'][cutoff]-35000
        base=dict(month=self.month,ids=ro(ids),decision_ms=ro(q['t'][ids]),fill=ro(f),state=ro(state),basis=ro(frame[:,240:406].astype('f4')),renewal_distribution=ro(frame[:,542:584].reshape(N,3,14).astype('f4')),parent=ro(parent),eligible=ro(eligible),embargo=ro(embargo),complete_month=(cutoff==full_len-1),source_ref_cash=ro(label[:,58:60]),source_ref_valid=ro((ready>=0)&(label[:,57]>0)),source_ref_ready=ro(ready),frozen_reference_scores=ro(score))
        result=dict(source_candidates=N,independent_nonparent_candidates=int((parent<0).all(1).sum()),mature_source=len(known),strict_virtual_source_paths=int(valid.sum()),recipient_input_lanes=6,own_and_incoming_lanes=len(lanes),premature_rejections=early,native_strict_path_checks=native_checks,actual_settlements=len(actual),source_route_counts=source_routes)
        return R145RecipientInputs(self.source,q,base,ro(cash),ro(valid),ro(maturity),actual,lanes,result)

class R145RecipientInputs:
    def __init__(self,source,q,base,cash,valid,maturity,actual,lanes,receipt):self.source=source;self.q=q;self.base=base;self.cash=cash;self.valid=valid;self.maturity=maturity;self.actual=actual;self.lanes=lanes;self.receipt=receipt;self.correction=load(ROOT/'original_v20/research.py',{'correction'})['correction']
    @classmethod
    def restore(cls,path,diagnostic=False):
        from r132_native_connection import read_recipient_history
        source=R145Source();return cls(source,*read_recipient_history(path,source,"R145",diagnostic))
    def prepare(self,recipient,teacher,mode,target_month,forecast=None,*,diagnostic=False):
        b,s=recipient;t,ts=teacher;key=(b,s,-1,0) if recipient==teacher else (b,s,t,ts)
        if key not in self.lanes or mode not in (0,1) or target_month!=self.base['month']+1:raise ValueError('recipient or prior-month contract')
        if not diagnostic and not self.base['complete_month']:raise ValueError('incomplete native month is diagnostic only')
        a=self.base
        if t==0:
            i=[i for i,side in self.actual if side==ts and a['embargo'][i]];c=np.array([self.actual[i,ts][9] for i in i],'i8')
            return dict(domain='actual_observed_stage0',ids=ro(a['ids'][i]),basis=ro(a['basis'][i]),state=ro(a['state'][i]),signed_cash=ro(c),calibration_binding=None,reason='unexecuted competing-admission actual outcomes censored')
        # Whole native candidate universe remains available for each virtual
        # teacher. Side-specific targets stay distinct. No inherited frozen
        # scores are relabeled as new book-specific out-of-fit predictions.
        history={k:v for k,v in a.items() if k not in ('source_ref_cash','source_ref_valid','source_ref_ready','frozen_reference_scores','renewal_distribution')};history.update(cash=self.cash[t-1],valid=self.valid,maturity=self.maturity,side_target=ro(self.cash[t-1,:,ts]),teacher_side=ts)
        domain='strict_profit' if t==1 else 'strict_signed_loss'
        if forecast is None:return dict(domain=domain,history=history,calibration_binding=None,reason='independent prior out-of-fit forecast bank required')
        f=forecast
        if f.domain!='book_out_of_fit' or f.book!=t or f.recipient!=recipient or f.month!=a['month'] or not np.array_equal(f.ids,a['ids']) or not np.array_equal(f.decision_ms,a['decision_ms']) or len(f.fit_through_ms)!=2 or any(z>=a['decision_ms'].min() for z in f.fit_through_ms) or len(f.model_sha256)!=2 or any(len(z)!=64 for z in f.model_sha256) or f.scores.shape!=(len(a['ids']),2) or not np.isfinite(f.scores).all():raise ValueError('invalid independent book forecast provenance')
        n=len(a['ids']);d=np.tile(a['ids'].astype('i4'),(3,1));el=np.zeros((3,n),'u1');el[0]=a['eligible'];y=np.zeros((3,n,2),'i8');y[0]=self.cash[t-1];v=np.zeros((3,n),bool);v[0]=self.valid
        # Bind the original grid and correction signatures, but do not run a
        # new calibration, choose new thresholds, or alter trading authority.
        # Both side forecasts remain independent, then compete under the
        # original three-slot allocator and four-grade constraints.
        grid=inspect.signature(self.source.grid).bind(self.q,d,el,y,v,a['parent'][:,mode],ro(f.scores),a['month'],mode)
        correction=inspect.signature(self.correction).bind(a['parent'][:,mode],y[0],v[0],ro(f.scores))
        return dict(domain=domain,history=history,calibration_binding=grid,correction_binding=correction)
