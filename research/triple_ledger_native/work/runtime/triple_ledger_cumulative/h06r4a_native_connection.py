"""Original H06R 4A APEEG native book connection, no fitting or authority.
Original scanner and policy functions untouched. Loss has independent signed
objective targets over the same executable grid actions; signed physical
geometry and signed cash are retained. Virtual reference request indices are retrospective comparator indices only,
never actual orders or prospective signals.
"""
import ast, json, hashlib
from collections import Counter
from pathlib import Path
from functools import partial
from inspect import signature
import numpy as np
from h06r4c_pretraining import A, O, H, MODES, NA, F, S, N, lib, ptr, scan, gaps, sha
from h04_pretraining import original_defs, ro, immutable_npz, W

ROLES=('harvest','survive','runner','recover','joint')
POLICIES=tuple((mode,role,memory) for mode in MODES for role in ROLES for memory in ((False,True) if mode=='joint' else (False,)))

def source_functions(rv,rk):
    # Independent original globals for each recipient's deferred solver call.
    return original_defs(A/'run.py',('basis','fit','memfit','pred','requests','score'),(),dict(np=np,NA=NA,INF=2147483647,h=__import__('types').SimpleNamespace(**H),REFV=rv,REFK=rk))

class GridReceiver:
    def __init__(self,front):
        self.front=front; self.q=front.q; self.month=front.month; self.cutoff=front.cutoff
        self.packets={}; self.lanes={}
        receipt=json.loads((A/f'complete_{self.month}.json').read_text())['files']
        for p in (f'models_{self.month}.npz',f'gates_{self.month}.json'):
            if sha(A/p)!=receipt[p]: raise ValueError('original 4A bank changed')
        self.bank=immutable_npz(A/f'models_{self.month}.npz'); self.gates=json.loads((A/f'gates_{self.month}.json').read_text())
        self.gap=gaps(self.q)
    def prepare(self):
        q=self.q; records=self.front.records
        if not records:return
        f=np.array([r['fill'] for r in records],'i4'); s=np.array([r['side'] for r in records],'i1')
        ready=np.array([r['ready'] for r in records],'i4'); ends=[]; refs=[]; refcash=[]; known=[]
        for m,ff,ss,rr in zip(records,f,s,ready):
            b=int(m['book']); e=int(m['exit']); assert 0<=ff<rr<len(q)
            ok=ff<e<rr and q['t'][e]-q['t'][ff]<=30000 and self.gap[e]==self.gap[ff]
            cash=int(q['b'][e])-int(q['a'][ff])-2 if ok and ss==0 else int(q['b'][ff])-int(q['a'][e])-2 if ok else 0
            if ok and cash!=int(m['cash']): raise ValueError('4A book endpoint cash mismatch')
            # Original grade fills request+1. For a matured virtual endpoint,
            # its preceding quote is an explicitly retrospective comparator,
            # never an observed order. Actual requires its genuine request.
            r=int(m['reference']) if b==0 else int(e-ff-1)
            r=r if ok and r>0 and ff+r+1==e and (b!=0 or bool(m['reference_known'][0]) and int(m['reference_cash'][0])==cash) else -1
            ref_ok=bool(ok and r>0)
            refs.append(r); refcash.append(cash if ref_ok else 0); known.append(ref_ok)
            ends.append(e if b==0 and ok else ff if b==0 else rr-1)
        refs=np.array(refs,'i4'); ends=np.array(ends,'i4'); refcash=np.array(refcash,'i4'); known=np.array(known,bool)
        handle=lib.make(ptr(q),len(q)); assert handle
        try:
            for start in range(0,len(f),256):
                stop=min(start+256,len(f)); d=scan(handle,f[start:stop],s[start:stop],refs[start:stop]);
                for local,i in enumerate(range(start,stop)):
                    x,o,g,v,rq=(a[local:local+1].copy() for a in d); b=records[i]['book']; end=ends[i]
                    invalid=(o<=0)|(f[i]+o>end)
                    x[invalid]=0; o[invalid]=-1; g[invalid]=-1
                    # Every candidate fill must be within that book's observed horizon.
                    invalid_action=invalid[:,:,None]|(rq<=0)|(f[i]+rq+1>end)
                    v[invalid_action]=NA; rq[invalid_action]=-1
                    signed=tuple(ro(a) for a in (x,o,g,v,rq)); objective_cash=v.copy(); mask=v!=NA
                    if b==2: objective_cash[mask]=-v[mask]
                    obj=(signed[0],signed[1],signed[2],ro(objective_cash),signed[4]); pred={}; requests={}
                    if self.month>1:
                        for mode in MODES:pred[mode]=ro(O['pred'](signed,self.bank[mode],mode))
                    for mode,role,mem in POLICIES:
                        name=f'{mode}_{role}'+('_memory' if mem else '')
                        gate=self.gates.get(name,1e9); r=refs[i:i+1]
                        out=O['requests'](r,signed,pred[mode],mode,gate,role,self.bank['memory'] if mem else None) if gate<1e8 and self.month>1 else r.copy()
                        # Frozen signed research inference only. No policy decision at or beyond own endpoint.
                        out=np.where((out>0)&(f[i]+out+1<=end),out,-1).astype('i4'); requests[name]=ro(out)
                    self.packets[i]=dict(meta=records[i],signed=signed,objective=obj,end=int(end),reference_request=int(refs[i]),reference_domain='actual_observed_request' if b==0 else 'matured_virtual_comparator',reference_known=bool(known[i]),reference_signed=int(refcash[i]),reference_objective=int(-refcash[i] if b==2 else refcash[i]),frozen_signed_predictions=pred,frozen_reference_requests=requests)
        finally:lib.destroy(handle)
    def connect(self):
        self.prepare(); counts=Counter(); books=Counter()
        for lane in self.front.lane_map:
            key=ast.literal_eval(lane['key']); b,s=lane['teacher']; ps=sorted((self.packets[j] for j in lane['paths']),key=lambda p:(p['meta']['fill'],tuple(p['meta']['identity'])))
            assert all((p['meta']['book'],p['meta']['side'])==(b,s) for p in ps)
            self.lanes[key]=dict(teacher=(b,s),packets=ps); counts['routed_paths']+=len(ps)
            counts['nonempty_origins']+=bool(ps); counts['policy_interfaces']+=len(POLICIES)
            for p in ps:
                d=p['objective']; books[str(b)]+=int((d[3]!=NA).sum());counts['known_actions']+=int((d[3]!=NA).sum());counts['landmarks']+=int((d[1]>0).sum())
        return dict(counts,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),unique_paths=len(self.packets),known_action_labels_by_book=dict(books),original_modes=list(MODES),original_policies=len(POLICIES),fit_called=False,authority_changed=False)
    def deferred(self,key,cutoff_ms,fold_split_ms):
        """Original fit and frozen-reference memory callable, unexecuted.
        Cutoff is strictly after observation maturity; caller supplies original
        previous-month first-65%-days split, never fit on the diagnostic prefix.
        """
        if fold_split_ms>cutoff_ms:raise ValueError('future split')
        ps=[p for p in self.lanes[key]['packets'] if self.q['t'][p['meta']['ready']]<cutoff_ms]
        d=tuple(ro(np.concatenate([p['objective'][i] for p in ps])) if ps else np.empty((0,*shape),dtype=typ) for i,(shape,typ) in enumerate((((S,F),'f4'),((S,),'i4'),((S,),'i1'),((S,N),'i4'),((S,N),'i4'))))
        f=np.array([p['meta']['fill'] for p in ps],'i4'); rv=ro(np.array([p['reference_objective'] for p in ps],'i4')); rk=ro(np.array([p['reference_known'] for p in ps],bool)); mask=ro(self.q['t'][f]+30000<fold_split_ms)
        funcs=source_functions(rv,rk)
        return dict(fits={mode:partial(funcs['fit'],d,mask,mode) for mode in MODES}, memory=partial(funcs['memfit'],d,mask,rv,rk),inference=funcs['pred'],policy=funcs['requests'],grader=funcs['score'],data=d,mask=mask,reference_known=rk,reference_value=rv,fit_called=False)
    def calibration_arguments(self,key,cutoff_ms,fold_split_ms):
        # Source-native calibration is the complement of the first-65%-day
        # fit partition. The caller must supply an independently fitted book bank
        # after authorization; no new model or threshold is selected here.
        ps=[p for p in self.lanes[key]['packets'] if self.q['t'][p['meta']['ready']]<cutoff_ms and self.q['t'][p['meta']['fill']]>=fold_split_ms]
        return dict(packets=ps,policies=POLICIES,thresholds=(0,10,25,50,100),latencies=(0,250),policy_evaluator=partial(self.policy_evidence,key,cutoff_ms,fold_split_ms),fit_called=False)
    def policy_evidence(self,key,cutoff_ms,fold_split_ms,models,gates):
        # Isolated original research callables; no runtime authority. Strict
        # endpoint masks prevent Actual or virtual path from extending beyond
        # the observation contract. No threshold calibration invoked here.
        if models is None or gates is None:raise ValueError('explicit independent bank and gates required')
        ps=[p for p in self.lanes[key]['packets'] if self.q['t'][p['meta']['ready']]<cutoff_ms and self.q['t'][p['meta']['fill']]>=fold_split_ms]
        for p in ps:
            m=p['meta'];b=m['book']; f=np.array([m['fill']],'i4');s=np.array([m['side']],'i1');r=np.array([p['reference_request']],'i4');d=p['objective'];end=p['end'];q=self.q[:end+1];gap=self.gap[:end+1]
            if end<=f[0]:continue
            pred={mode:O['pred'](d,models[mode],mode) for mode in MODES}
            for mode,role,mem in POLICIES:
                name=f'{mode}_{role}'+('_memory' if mem else '')
                t=gates[name]; req=O['requests'](r,d,pred[mode],mode,t,role,models['memory'] if mem else None) if t<1e8 else r.copy()
                for lat in (0,250):
                    v,k,e=H['grade'](q,gap,f,s,req,lat);ref,rk,re=H['grade'](q,gap,f,s,r,lat)
                    if not p['reference_known']:rk[:]=False
                    yield dict(identity=m['identity'],policy=name,latency=lat,request=req,exit=e,known=k,reference_known=rk,signed_cash=v,reference_signed_cash=ref,objective_cash=-v if b==2 else v,reference_objective_cash=-ref if b==2 else ref,reference_domain=p['reference_domain'])
