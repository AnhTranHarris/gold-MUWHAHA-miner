"""Independent HFT08 strict reference from received quotes and frozen source heads.

The original exit-reference chain was H01 ridge joint -> H03 ordered initial
-> H06R4C fib harvest -> H06R4S ledger-race profit -> H06R4X ledger profit.
Evaluate only the received prefix; never consult historical request arrays.
No authority over orders. An unresolved comparator is not a negative example.
"""
from collections import Counter
from pathlib import Path
import ctypes as C
import hashlib
import json
import numpy as np
from h06r4c_pretraining import W, H06R4CSource, O, lib, scan, gaps, ptr, original_defs
from h06r4r_pretraining import R, R4, scan as race_scan
from h06r4u_pretraining import U, D as CONTRACT
from received_quote_input import ReceivedQuoteInput, verify_model_assets
from h03_pretraining import H03Source

P=C.c_void_p
def pinned(root,name):
    p=root/name
    pins={n.strip():h for h,n in (line.split(maxsplit=1) for line in (root/'SHA256SUMS').read_text().splitlines() if line.strip())}
    with p.open('rb') as f: actual=hashlib.file_digest(f,'sha256').hexdigest()
    if pins.get(name)!=actual:raise ValueError('strict reference asset mismatch: '+name)
    return p

class ReceivedStrictComparator:
    def __init__(self,q,month,received=None):
        self.q=q;self.month=int(month);self.received=received;self.stats=Counter()
        self.ready=False;self.last={}
    def _load(self):
        if self.ready:return
        m=self.month;h1=W/'original_h01';h3=W/'original_h03'
        self.h1lib=C.CDLL(str(W/'h01_original_lifecycle.so'))
        self.h1lib.scan.argtypes=[P,C.c_int,P,P,C.c_int]+[P]*5
        self.h1lib.scan.restype=None
        self.h1=original_defs(h1/'research.py',('scan','basis','predict_ridge','execute'),(),dict(np=np,lib=self.h1lib,K=10,W=36,NA=-2147483648))
        self.h1ridge={};self.h1threshold=None
        if m>1:
            with np.load(pinned(h1,f'selective_models_{m:02}/ridge.npz'),allow_pickle=False) as z:self.h1ridge={k:z[k] for k in z.files}
            with np.load(pinned(h1,f'selective_models_{m:02}/thresholds.npz'),allow_pickle=False) as z:self.h1threshold=z['ridge']
        self.h3lib=C.CDLL(str(pinned(h3,'refine.so')))
        self.h3lib.evaluate.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P,P]
        self.h3lib.evaluate.restype=None
        with np.load(pinned(h3,f'refine_model_{m}.npz'),allow_pickle=False) as z:self.h3={k:z[k] for k in ('coef','enabled','threshold')}
        self.c=H06R4CSource(ReceivedQuoteInput(self.q,m),m)
        verify_model_assets(R4,m,[f'gates_{m}.json',f'models_{m}.npz'])
        self.rgate=json.loads((R4/f'gates_{m}.json').read_text()).get('ledger_race_profit')
        self.rb={}
        with np.load(R4/f'models_{m}.npz',allow_pickle=False) as z:
            for k in z.files:
                name,g=k.rsplit('_',1);self.rb.setdefault(name,{})[int(g)]=z[k]
        verify_model_assets(CONTRACT,m,[f'gates_{m}.json',f'models_{m}.npz'])
        self.xgate=json.loads((CONTRACT/f'gates_{m}.json').read_text()).get('ledger',{})
        self.xb={}
        with np.load(CONTRACT/f'models_{m}.npz',allow_pickle=False) as z:
            for k in z.files:
                name,g,j=k.rsplit('_',2);self.xb.setdefault(name,{})[int(g),int(j)]=z[k]
        self.ready=True
    def _trace(self,f,s,cut):
        if self.received is None:return None
        spool=getattr(self.received,'guard_spool',None)
        if spool is not None:return spool.read(f,s,cut)
        a=self.received.at(f,s,cut);b=self.received.at(f,1-s,cut)
        if a is None or b is None:return None
        # Exact source 4U R99 trace coordinates, from the current offer publisher.
        if a['selected_side']!=s:return None
        t=np.zeros((1,12),'f4')
        t[0,:3]=not a['fallback'],a['capacity']/6.,a['parent_side']==s
        if not a['fallback']:
            t[0,3:5]=np.tanh([a['margin'],b['margin']])
            t[0,5:8]=np.tanh(a['actual'][0]/3),a['actual'][1],a['virtual']
        return np.nan_to_num(t,nan=0,posinf=1,neginf=-1)
    def evaluate(self,f,s,frontier):
        """Return (known strict ordinal or sentinel, causal readiness, provenance).
        frontier is inclusive. A positive result must have been received by it.
        Full 30-second horizon is required for final no-request status and
        for unresolved extension contracts; incomplete history is censored.
        """
        if not 0<=f<frontier<len(self.q) or s not in (0,1):raise ValueError('strict comparator frontier')
        self._load()
        deadline=int(self.q['t'][f])+30000
        end=min(frontier+1,int(np.searchsorted(self.q['t'][:frontier+1],deadline,side='right'))+1)
        q=self.q[:end];fa=np.array([f],'i4');sa=np.array([s],'i1')
        complete=bool(q['t'][-1]>deadline)
        # The native scanners use only the physically bounded received slice.
        x,req,_,_,meta=self.h1['scan'](q,fa,sa)
        choice=9
        if self.h1threshold is not None:
            states=x[0,:-1,27].astype(int)
            scores=np.full(9,-np.inf,'f4')
            for st in range(3):
                mask=(states==st)&(req[0,:-1]>=0)
                if mask.any():scores[mask]=self.h1['predict_ridge'](x[0,:-1][mask],self.h1ridge[f'{s}_{st}'])
            limits=self.h1threshold[s,states]
            hits=np.flatnonzero(np.isfinite(limits)&(scores>=limits)&(req[0,:-1]>=0))
            if len(hits):choice=int(hits[0])
        rq=self.h1['execute'](q,fa,sa,req,meta,np.array([choice],'i1'))[0]
        r=np.where(rq>=0,rq-fa,-1).astype('i2');steps=[int(r[0])]
        cand=np.empty((1,5,3,6),'i2')
        self.h3lib.evaluate(ptr(q),len(q),ptr(fa),ptr(sa),ptr(r),1,ptr(self.h3['coef']),ptr(self.h3['enabled']),ptr(cand))
        r=H03Source._refine_requests(cand,r,sa,self.h3['threshold'])['ordered_initial'].astype('i4');steps.append(int(r[0]))
        gate=self.c.gates.get('fib_harvest',1e9)
        if gate is not None and gate<1e8:
            e=lib.make(ptr(q),len(q))
            if not e:raise RuntimeError('strict APEEG scanner')
            try:
                data=scan(e,fa,sa,r,False)
                r=O['requests'](r,data,O['pred'](data,self.c.models['fib'],'fib'),'fib',gate,'harvest')
            finally:lib.destroy(e)
        steps.append(int(r[0]))
        if self.rgate is not None:
            x,o,_=race_scan(q,gaps(q),fa,sa,r,False)
            i,j=np.where(o>0)
            if len(i):
                z=dict(f=fa,s=sa,r=r,i=i.astype('i4'),off=o[i,j],x=x[i,j])
                z['g']=(sa[i]*3+z['x'][:,11]).astype('i1');z['basis']=R['design'](z['x'])
                ap=R['hazardpred'](z,self.rb.get('actual_h',{}));sp=R['hazardpred'](z,self.rb.get('source_h',{}))
                r=R['decide'](z,R['policy'](z,'ledger_race',ap,sp,self.rb['ledger_race']),self.rgate,'profit')
        steps.append(int(r[0]))
        if self.xgate.get('profit') is not None:
            x,o,req,bar,_=U['scan'](q,gaps(q),fa,sa,r,False)
            if o[0]>0 and x[0,0]>0:
                tr=self._trace(f,s,end)
                if tr is None:
                    self.stats['trace_unavailable']+=1
                    return None,None,dict(stages=steps,reason='4X_received_trace_unavailable')
                z=dict(x=x,o=o,req=req,trace=tr,s=sa,r=r,role=(x[:,0]>0).astype('i1'))
                selected=U['select'](z,U['predict'](z,'ledger',self.xb.get('teacher',{}),self.xb['ledger']),self.xgate,1)
                r=U['requests'](z,selected)
                if selected[0]>=0 and r[0]<=0 and not complete:
                    self.stats['contract_pending']+=1
                    return None,None,dict(stages=steps,reason='4X_contract_pending')
        steps.append(int(r[0]));self.stats['evaluations']+=1
        # Reject gaps instead of interpreting missing quotes as a no-request.
        if np.any(np.diff(q['t'][f:])>2000):
            self.stats['gap_censored']+=1
            return None,None,dict(stages=steps,reason='quote_gap')
        rr=f+int(r[0])
        if r[0]>0 and rr<end and int(q['t'][rr])-int(q['t'][f])<26500:
            self.stats['strict_observed']+=1
            return rr,rr,dict(stages=steps,reason='received_request')
        if complete:
            self.stats['deadline_observed']+=1
            return -26501,end-1,dict(stages=steps,reason='received_deadline')
        self.stats['pending']+=1
        return None,None,dict(stages=steps,reason='awaiting_received_request_or_deadline')
