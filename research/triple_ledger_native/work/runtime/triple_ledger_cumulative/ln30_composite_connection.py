"""LN30 source-native composite inference and book-owned learner inputs.
Uses the original V15F schedule and live upstream reference streams. No fitting,
recalibration, new authority or historical cache regeneration.
"""
from pathlib import Path
from types import SimpleNamespace
import ast, hashlib, inspect, json, tempfile, zipfile
import numpy as np,pandas as pd,lightgbm as lgb
from ln26_29_connection import W,R,D,func,predict,model,run,js
from ln30_original_admission import LN30AdmissionReceiver
DAY=86400000
PIN='a3837c50633af0bdacf66731a4cfd70fbea936a7626309bc778094ccc81251a9'
ARCHIVE='R9_HYBRIDGATE_ENTRY_ONLY_V14_V15F_SOURCE_20261123.zip'
MEMBER='V15_RESEARCH/V15F_INDEPENDENT_SOURCE_REPLAY.csv'

def legacy_archive():
    for p in (W/'original_ln_later'/ARCHIVE,W.parent/ARCHIVE,W.parent.parent/ARCHIVE):
        if p.is_file():
            if hashlib.sha256(p.read_bytes()).hexdigest()!=PIN:raise ValueError('V15F archive pin mismatch')
            return p
    raise FileNotFoundError(ARCHIVE)

def legacy(month,qt):
    with zipfile.ZipFile(legacy_archive()) as z:
        a=pd.read_csv(z.open(MEMBER))
    assert len(a)==268270
    a=a[(a.month==month)&(a.entry_time_msc>=qt[0])&(a.entry_time_msc<qt[-1])].sort_values('entry_time_msc')
    t=a.entry_time_msc.to_numpy('i8');p=np.column_stack([a.side==1,a.side==-1]).astype('f4')
    assert np.array_equal(qt[np.searchsorted(qt,t)],t),'source V15F clock incompatible with native tape'
    return t,p

class Stream:
    asof=staticmethod(func('LN30','sequence.py','asof',cls='Stream'))
    x=func('LN30','sequence.py','x',cls='Stream')
    fx=func('LN30','mil.py','fx',cls='Multi')
    def __init__(self,parent,admission):
        self.m=parent.front.month;q=parent.q;qt=q['t'];self.ft,self.ff=admission.branches['a'][:2]
        self.p=np.stack([admission.branches[n][2] for n in 'abc'],axis=1)
        self.ot=np.empty(0,'i8');self.op=np.empty((0,2),'f4')
        if self.m>=5:
            a,p=parent.parent_expert;self.ot=a['t'];self.op=p
        self.rt,_,x,self.rp=parent.streams['LN27'];self.raw=np.empty(len(x),[('t','<i8'),('x','<f4',(80,))]);self.raw['t']=self.rt;self.raw['x']=x
        self.lt,self.lp=legacy(self.m,qt)
        self.t=np.union1d(np.union1d(self.ft,self.ot),self.lt);i=np.searchsorted(qt,self.t,'right');assert np.all(i<len(qt));self.f=qt[i];assert np.all(self.t<self.f)

class LN30CompositeReceiver:
    def __init__(self,parent,admission,journal=None):
        self.parent=parent;self.admission=admission;self.journal=journal;self.q=parent.q;self.month=parent.front.month
        self.routes={k:v['source'] for k,v in parent.lanes.items()};self.streams={};self.policies={};self.books={};self.labels={};self.packets={}
    def connect(self):
        c=self.c=Stream(self.parent,self.admission);q=self.q;qt=q['t'];t,f=c.t,c.f;ix=np.arange(len(t));d=D('LN30');self.t=t;self.f=f
        self.seq=np.stack([c.x(ix,s) for s in (1,-1)],1);self.mil=np.stack([c.fx(ix,s) for s in (1,-1)],1)
        assert self.seq.shape==(len(t),2,128) and self.mil.shape==(len(t),2,208)
        self.seqscore=np.stack([np.column_stack([predict(d/(n+'.lgb'),self.seq[:,j]) for n in ('sequence_global','sequence_rank')]) for j in range(2)],1).astype('f4')
        mil=model(d/'mil.lgb');self.milscore=np.column_stack([1/(1+np.exp(-np.clip(mil.predict(self.mil[:,j],raw_score=True,num_threads=2)-4,-30,30))) for j in range(2)]).astype('f4')
        ids=np.searchsorted(qt,t);assert np.array_equal(qt[ids],t)
        from ln26_33_teacher_connection import scan
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);q.tofile(root/'q.bin');self.ecox=scan(root,'fast',ids,155);tx=scan(root,'trajectory',ids,144)
            self.train_t,self.train_f,_,dx=self.admission.branches['d'];train_ids=np.searchsorted(qt,self.train_t);assert np.array_equal(qt[train_ids],self.train_t);self.train_struct=dx;self.train_fast=dx[:,:155].copy();self.train_role=dx[:,:177].copy();train_tx=scan(root,'trajectory',train_ids,144)
        self.eco=np.column_stack([predict(d/('economic_'+s+'.lgb'),self.ecox) for s in ('buy','sell')]).astype('f4')
        side_x=func('LN30','trajectory_rank.py','side_x');self.traj=np.stack([side_x(tx,s) for s in (1,-1)],1);self.train_traj=np.stack([side_x(train_tx,s) for s in (1,-1)],1)
        self.trajscore=np.stack([np.column_stack([predict(d/(n+'.lgb'),self.traj[:,j]) for n in ('trajectory_global','trajectory_rank')]) for j in range(2)],1).astype('f4')
        old=np.zeros_like(self.milscore);has=np.zeros(len(t),'f4');j=np.searchsorted(t,c.ot);assert np.array_equal(t[j],c.ot);old[j]=c.op;has[j]=1;self.old=old;self.has=has
        features=func('LN30','calibration.py','features',dict(DAY=DAY));self.calx=np.stack([features(t,self.milscore,self.eco,old,has,ix,j,True) for j in range(2)],1)
        self.calscore=np.stack([np.column_stack([predict(d/f'calibration_phase{k}.lgb',self.calx[:,j] if k else self.calx[:,j,:-2]) for k in range(2)]) for j in range(2)],1).astype('f4')
        static=func('LN30','shadow_state.py','static');self.static=np.stack([static(c,ix,j) for j in range(2)],1)
        state=func('LN30','shadow_state.py','state_features',dict(NST=12),jit=True);fixed=func('LN30','shadow_state.py','fixed_state',dict(NST=12,state_features=state),jit=True)
        # Source-defined fixed reference shadow admissions; these are not actual cash trades.
        pr=self.admission.policies['free' if self.month>=5 else 'c'];fo=np.searchsorted(qt,pr[:,1]);fs=pr[:,2].astype('i1');o=np.ascontiguousarray(ids);b=np.ascontiguousarray(q['b']);a=np.ascontiguousarray(q['a']);qt=np.ascontiguousarray(qt)
        assert np.array_equal(qt[fo],pr[:,1]);self.shadow=np.stack([np.column_stack([self.static[:,j],fixed(qt,b,a,o,fo,fs,s)]) for j,s in enumerate((1,-1))],1)
        self.nostate=np.column_stack([predict(d/'shadow_0.lgb',self.static[:,j]) for j in range(2)]).astype('f4')
        self.shadowscore=np.column_stack([predict(d/'shadow_1.lgb',self.shadow[:,j]) for j in range(2)]).astype('f4')
        for n,x,p in [('sequence',self.seq,self.seqscore),('mil',self.mil,self.milscore),('economic',self.ecox,self.eco),('calibration',self.calx,self.calscore),('trajectory',self.traj,self.trajscore),('shadow',self.shadow,self.shadowscore)]:self.streams['LN30_union_'+n]=(t,f,x,p)
        # Original selected configurations only; May–Sep integrated evaluation domain.
        if self.month>=5:
            admit=func('LN30','research.py','admit',jit=True)
            def policy(n,v,th,cd):
                j=admit(t,v.max(1),th,cd);self.policies[n]=dict(t=t[j],f=f[j],side=np.where(v[j,0]>=v[j,1],1,-1),score=v[j].max(1),reference_only=True)
            g=js(d/'sequence_selected.json');policy('sequence',self.seqscore[:,:,0]*np.exp(g['rank_weight']*np.clip(self.seqscore[:,:,1],-3,3)),g['threshold'],g['cooldown_ms'])
            g=js(d/'selected_m_1000.json');policy('mil',self.milscore,g['threshold'],g['cooldown_ms'])
            g=js(d/'economic_selected.json');v=self.eco if g['mode']=='pure' else (self.milscore if g['mode']=='mil' else np.maximum(self.milscore,old))*(np.maximum(self.eco,1e-5)/.2)**g['weight'];policy('economic',v,g['threshold'],g['cd'])
            g=js(d/'calibration_selected.json');policy('calibration',self.calscore[:,:,g['phase']],g['threshold'],g['cd'])
            g=js(d/'trajectory_selected.json');v=(self.trajscore[:,:,0] if g['mode']=='direct' else self.calscore[:,:,1])*np.exp(g['weight']*np.clip(self.trajscore[:,:,1],-3,3));policy('trajectory',v,g['threshold'],g['cd'])
            flatten=func('LN30','shadow_state.py','flatten');infer=func('LN30','shadow_state.py','infer',jit=True);closed=func('LN30','shadow_state.py','closed_loop',dict(NSTATIC=15,NST=12,DAY=DAY,state_features=state,infer=infer),jit=True)
            g=js(d/'shadow_selected.json');j,s,v,_=closed(qt,b,a,t,o,np.searchsorted(qt,t,'right'),self.static[:,0].copy(),self.static[:,1].copy(),self.calscore[:,:,1].copy(),self.nostate,g['threshold'],g['weight'],1500,flatten(model(d/'shadow_1.lgb')),np.ones(len(t),bool));self.policies['shadow']=dict(t=t[j],f=f[j],side=s,score=v,reference_only=True)
        if self.journal is not None:
            for b in range(3):
                y,near,known,ready=self.journal.labels(b,t,f);self.books[b]=dict(y=y,near=near,known=known,ready=ready,refs=self.journal.references(b))
        # Independent book-side learner observations, never a frozen forecast promoted to an independent trained bank.
        for key,(b,s) in self.routes.items():
            if b not in self.books:continue
            z=self.books[b];v=z['known'][:,s];self.packets[key]=dict(source=(b,s),features={n:(x[:,s] if x.ndim==3 else x) for n,(_,_,x,_) in self.streams.items()},known=v,labels=z['y'][:,s],ready=z['ready'][:,s])
        return dict(archive_sha256=PIN,legacy_population=268270,legacy_in_prefix=len(c.lt),union_candidates=len(t),original_composite_heads=11,feature_widths={n:int(x.shape[-1]) for n,(_,_,x,_) in self.streams.items()},policies={n:len(v['t']) for n,v in self.policies.items()},recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),native_known={str(b):int(z['known'].sum()) for b,z in self.books.items()},native_negatives={str(b):int((z['known']&~z['y']).sum()) for b,z in self.books.items()},fit_called=False,reference_only=True,authority_changed=False)
    def prepare_reference_role_fold(self,archive,*,rng,cutoff_ms,complete_candidates=False):
        """Original role teacher contract, independent of the three native books."""
        from ln30_composite_learning import prepare_reference_role_fold
        return prepare_reference_role_fold(self,archive,self.month,rng=rng,cutoff_ms=cutoff_ms,complete_candidates=complete_candidates)
    def prior_features(self,book,prior):
        """Deferred independently learned input provider; no fit is performed.
        Book ownership and availability must be explicit. Same original transforms.
        """
        if prior['book']!=book:raise ValueError('cross-book prior cannot replace book-owned learning state')
        t=self.t;ix=np.arange(len(t));cal=None;shadow=None
        if 'calibration' in prior:
            z=prior['calibration'];p,e,old,has=[np.asarray(z[n]) for n in ('mil','economic','expert','expert_present')]
            assert p.shape==e.shape==old.shape==(len(t),2) and has.shape==(len(t),)
            ready=np.asarray(z['available_ms']);assert ready.shape==(len(t),) and np.all(ready<=t)
            assert all(np.isfinite(x).all() for x in (p,e,old,has))
            feat=func('LN30','calibration.py','features',dict(DAY=DAY));cal=np.stack([feat(t,p,e,old,has,ix,j,True) for j in range(2)],1)
        if 'shadow' in prior:
            z=prior['shadow'];dt=np.asarray(z['decision_ms']);ft=np.asarray(z['fill_ms']);s=np.asarray(z['side'],'i1');av=np.asarray(z['available_ms']);qt=np.ascontiguousarray(self.q['t']);qb=np.ascontiguousarray(self.q['b']);qa=np.ascontiguousarray(self.q['a'])
            assert len(dt)==len(ft)==len(s)==len(av) and np.all(dt<ft) and np.all(av<=ft) and np.all(np.diff(ft)>=0) and np.all(np.isin(s,(-1,1)))
            fo=np.searchsorted(qt,ft);assert np.all(fo<len(qt)) and np.array_equal(qt[fo],ft);o=np.searchsorted(qt,t)
            state=func('LN30','shadow_state.py','state_features',dict(NST=12),jit=True);fixed=func('LN30','shadow_state.py','fixed_state',dict(NST=12,state_features=state),jit=True)
            shadow=np.stack([np.column_stack([self.static[:,j],fixed(qt,qb,qa,o,fo,s,sign)]) for j,sign in enumerate((1,-1))],1)
        return cal,shadow
    def read(self,key,cutoff):
        p=self.packets[key];v=p['known']&(p['ready']<cutoff);return dict(features={n:x[v] for n,x in p['features'].items()},labels=p['labels'][v],maturity=p['ready'][v],fit_allowed=False,source=p['source'])
