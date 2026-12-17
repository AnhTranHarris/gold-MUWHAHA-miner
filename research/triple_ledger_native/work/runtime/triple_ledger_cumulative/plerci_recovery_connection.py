"""PLERCI04–07: original latency-conditioned recovery banks and learning data.
Frozen inference, native observations, and retrospective comparator targets are
separate. No fit, new authority, account mutation, or fictitious Actual labels.
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter
from types import SimpleNamespace
import ast, ctypes as C, json, hashlib
import numpy as np
import pandas as pd
import lightgbm as lgb
from plerci_sequence_connection import SequenceReceiver, E, G, LAT, cash, ptr, original_features, LGB_FIT
from h04_pretraining import W, original_defs
from hft02_03_connection import DeferredCall
D=W/'original_plerci'; R=D/'plerci_next'; V=D/'whatif_v3'; S=D/'plerci'
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); P=C.c_void_p; I=C.c_int
# Use original feature and target functions with exact archived source receipts.
restore=original_defs(V/'restore_receipts.py',('restore_month',),('META',),dict(np=np,json=json,ROOT=V))['restore_month']
roles=original_defs(S/'budget.py',('roles',),(),dict(np=np))['roles']
E.labels.argtypes=[P,I,P,P,I,P,P,P,P,P,P,P];E.labels.restype=None

def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
@lru_cache(maxsize=4)
def qload(month):
    path=W.parent/'tl_range05_scratch/raw'/f'month{month:02}.bin'
    pins={Path(n).name:h for h,n in (r.split() for r in (V/'RAW_QUOTES.sha256').read_text().splitlines())}
    assert sha(path)==pins[path.name],path
    return np.memmap(path,QT,'r')

def targets(c,h,gap,w):
    # Exact fit_next.py economic expressions, applied to a declared objective.
    g=c-h; benefit=np.minimum(c,0)-np.minimum(h,0)
    return np.column_stack([g+w*benefit,np.maximum(h-c,0)*(h>=5),np.maximum(benefit,0)*(gap[:,None]>0),g]).astype('f4')

def group_weights(ids):
    _,inv,n=np.unique(ids,return_inverse=True,return_counts=True);w=1./n[inv];return w*(len(w)/w.sum())

def learner_arguments(X,Y,ids,provenance):
    """Bind original three shared partitions + retain original 12 leaf labels.
    Actual fit is not called, even if this contract is exercised."""
    assert len(X)==len(Y)==len(ids) and X.shape[1]==83 and Y.shape[1]==12
    w=group_weights(ids);mean=np.average(Y,axis=0,weights=w)
    calls={k:DeferredCall.bind(LGB_FIT,X,Y[:,3*k:3*k+3].mean(1),w,'regression',18,prior_role=provenance) for k in range(3)}
    return dict(calls=calls,X=X,Y=Y,w=w,mean=mean,provenance=provenance)

def leaf_tables(Y,w,mean,train_leaf,eval_leaf):
    """Original fit_next.py shrinkage of 20 and pooled partition leaf layout.
    This requires actual trained partition leaves; never invent empty coefficients."""
    tabs={}
    for j in range(train_leaf.shape[1]):
        idx=train_leaf[:,j].astype('i4');ix=eval_leaf[:,j].astype('i4');nn=max(idx.max(),ix.max())+1;count=np.bincount(idx,weights=w,minlength=nn)
        tabs[str(j)]=np.column_stack([(np.bincount(idx,weights=w*Y[:,z],minlength=nn)+20*mean[z])/(count+20) for z in range(12)]).astype('f4')
    return tabs

class FrozenRecovery:
    def __init__(self,month):
        self.month=int(month);self.head={};self.parts={};self.tables={};self.res=[]
        if month==1:return
        self.cal=pd.read_csv(S/f'shock_cal_{month:02}.csv').iloc[0]
        self.weight=float(self.cal.loss_weight);self.buffer=float(self.cal.gap_buffer)
        for r in range(4):
            for s in range(2):
                pre=S/f'shock_m{month:02}_r{r}_s{s}'
                self.head[r,s]=[lgb.Booster(model_file=str(pre)+f'_head{k}.txt') for k in range(2)]
                self.parts[r,s]=lgb.Booster(model_file=str(pre)+'_partition.txt')
                with np.load(str(pre)+'_leaf.npz',allow_pickle=False) as a:self.tables[r,s]=dict(a)
        self.res=[lgb.Booster(model_file=str(R/f'm{month:02}_partition{k}.txt')) for k in range(3)]
        with np.load(R/f'm{month:02}_leaves.npz',allow_pickle=False) as a:self.restab=dict(a)
    def predict(self,X,typ,side):
        if not self.res:return None
        X=np.ascontiguousarray(X,'f4');typ=np.asarray(typ);side=np.asarray(side);n=len(X);p=np.zeros((n,60),'f4');role=np.where(typ>=6,3,roles(typ));assert X.shape==(n,83)
        if not n:return p
        for r,s in self.head:
            use=(role==r)&(side==s);Z=X[use]
            if not len(Z):continue
            p[use,:2]=np.column_stack([m.predict(Z,num_threads=1) for m in self.head[r,s]])
            le=self.parts[r,s].predict(Z,pred_leaf=True,num_threads=1);a=np.zeros((len(Z),46),'f4')
            for k in range(le.shape[1]):a+=self.tables[r,s][str(k)][le[:,k]]/le.shape[1]
            p[use,2:48]=a
        for k,m in enumerate(self.res):
            le=m.predict(X,pred_leaf=True,num_threads=1)
            for j in range(le.shape[1]):p[:,48:]+=self.restab[f'{k}_{j}'][le[:,j]]/(3*le.shape[1])
        assert np.isfinite(p).all();return p

class RecoveryReceiver:
    def __init__(self,sequence):
        self.seq=sequence;self.q=sequence.q;self.bank=FrozenRecovery(sequence.month);self.lanes={};self.cache={}
    def packet(self,p):
        r=p['record'];key=tuple(r['identity'])
        if key in self.cache:return self.cache[key]
        side=int(r['side']);book=int(r['book']);known=p['known'].all(1);q=self.q
        # A virtual endpoint is a comparator, never a scheduled hold request.
        # Existing packet construction already enforces endpoint/cash/quote continuity.
        # Gap-exposed outcomes require actual gap evidence; no imputed targets.
        gap=np.zeros(len(p['j']),'f4') # eligible existing packet paths are strictly continuous
        z=dict(record=r,j=p['j'],X=p['base'],known=known,signed_close=p['signed_close'],signed_hold=p['signed_hold'],objective_close=p['objective_close'],objective_hold=p['objective_hold'],gap=gap,reference=self.bank.predict(p['base'],p['typ'],np.full(len(p['j']),side,'i1')),provenance='observed-actual-three-latency' if book==0 else 'retrospective-virtual-comparator')
        self.cache[key]=z;return z
    def connect(self):
        counts=Counter();books={}
        for key,lane in self.seq.lanes.items():
            ps=[self.packet(p) for p in lane['paths']];self.lanes[key]=ps;b=lane['teacher'][0]
            c=Counter(paths=len(ps),events=sum(len(p['j']) for p in ps),known_comparator_rows=sum(int(p['known'].sum()) for p in ps),frozen_reference_rows=sum(len(p['reference']) for p in ps if p['reference'] is not None),nonempty=int(any(len(p['j']) for p in ps)))
            counts.update(c);books.setdefault(b,Counter()).update(c)
        return dict(counts,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},fit_called=False,authority_changed=False)
    def fit_arguments(self,key,cutoff_ms,*,prior_weight,prior_weight_maturity,prior_origin):
        """Independent prior weight must be supplied and matured. Native comparator
        targets are adapted, not mislabeled as original V3 independent account targets."""
        ps={tuple(p['record']['identity']):p for p in self.lanes[key] if self.q['t'][p['record']['ready']]<cutoff_ms and p['known'].any()}
        if not ps:return {}
        assert np.isfinite(prior_weight) and prior_weight>=0
        assert prior_weight_maturity<min(int(self.q['t'][p['j'][p['known']]].min()) for p in ps.values())
        assert prior_origin==tuple(next(iter(ps.values()))['record'][k] for k in ('book','side'))
        vals=list(ps.values());X=np.concatenate([p['X'][p['known']] for p in vals]);Y=np.concatenate([targets(p['objective_close'][p['known']],p['objective_hold'][p['known']],p['gap'][p['known']],prior_weight) for p in vals]);ids=np.repeat(np.arange(len(vals)),[p['known'].sum() for p in vals]);return learner_arguments(X,Y,ids,vals[0]['provenance'])

@lru_cache(maxsize=2)
def historical_source(month):
    """Original V3 signed source domain (oracle-side history, not native Actual)."""
    q=qload(month);v=restore(month);f=v['fill_ordinal'];s=v['correct_side'];n=len(f);assert np.array_equal(q['t'][f],v['fill_ms'])
    j=np.full((n,8),-1,'i4');typ=np.full((n,8),-1,'i1');x=np.empty((n,8,36),'f4')
    E.events(ptr(q),len(q),ptr(f),ptr(s),n,ptr(j),ptr(typ),ptr(x));u=j>=0;off=np.r_[0,np.cumsum(u.sum(1))].astype('i4');ids=np.repeat(np.arange(n,dtype='i4'),u.sum(1));j=j[u];typ=typ[u];x=x[u]
    geo=np.empty((len(j),24),'f4');pre=np.empty((n,18),'f4');G.geom(ptr(q),len(q),ptr(f),ptr(s),n,ptr(off),ptr(j),ptr(geo));E.precontext(ptr(q),ptr(f),n,ptr(pre))
    y=np.zeros((len(j),11),'f4');valid=np.zeros(len(j),'u1');outs=[np.ascontiguousarray(v[f'hft07_hft09_{l}'],'i8') for l in LAT]
    # Match original stressdata next-month bridge; necessary only for boundary paths.
    if month<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,qload(month+1)[:1]])
    E.labels(ptr(q),len(q),ptr(f),ptr(s),n,ptr(off),ptr(j),*[ptr(a) for a in outs],ptr(y),ptr(valid))
    t=q['t'][f];now=q['t'][j];k=np.searchsorted(f,j,'left');cad=[(k-np.searchsorted(t,now-w,'left')).astype('f4') for w in (1000,3000,7000,14000)];cad.append(np.minimum(30,np.where(k>0,(now-t[np.maximum(k-1,0)])*.001,30)).astype('f4'))
    X=np.column_stack([x,geo,*cad,pre[ids]]).astype('f4');end=np.maximum.reduce([a[:,4] for a in outs]);assert np.isfinite(X).all()
    # original preceding-month source benchmark budget, not model-estimated cash.
    src=pd.read_csv(V/'benchmark_comparison.csv',usecols=['policy','latency','cohort','basis','scope','period','key','gross_losing_usd','net_usd']).query("policy=='hft07_hft09' and latency==0 and cohort=='all_schedule' and basis=='observed_fills' and scope=='mapped_full' and period=='month'").set_index('key').loc[f'2026-{month:02}'];c=outs[0][:,5]/100.;surplus=c.sum()-src.net_usd;gap=abs(np.minimum(c,0).sum())-abs(src.gross_losing_usd);weight=max(0.,surplus)/max(1.,gap)
    return dict(X=X,y=y,valid=valid.astype(bool),ids=ids,j=j,end=end,weight=weight,typ=typ,side=s[ids])

def historical_arguments(month):
    a=historical_source(month-1);cut=int(qload(month)['t'][0]);sel=a['valid']&(a['end'][a['ids']]<cut);y=a['y'][sel];Y=targets(y[:,:3],y[:,3:6],y[:,10],a['weight']);binding=learner_arguments(a['X'][sel],Y,a['ids'][sel],'original-v3-retrospective-source')
    ref=pd.read_csv(R/f'fit_{month:02}.csv');stats=dict(month=month,train=int(sel.sum()),excluded_unmatured=int(a['valid'].sum()-sel.sum()),distinct_parents=int(np.unique(a['ids'][sel]).size),maturity_max=int(a['end'][a['ids'][sel]].max()),cutoff=cut,loss_weight=float(a['weight']),deferred_partitions=3)
    assert (ref.train==stats['train']).all() and (ref.excluded_unmatured==stats['excluded_unmatured']).all(),stats
    return binding,stats
