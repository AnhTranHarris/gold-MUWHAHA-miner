"""LN31 full original source mechanism receiver. No training or policy promotion.
Frozen reference forecasts, complete historical target domains and native book
observations are deliberately distinct. Offline teacher variants never forecast.
"""
from pathlib import Path
import ast, hashlib, inspect, tempfile, zipfile
from functools import lru_cache
import numpy as np
import pandas as pd
import lightgbm as lgb
from ln26_29_connection import W,R,D,func,js,predict
from ln26_33_teacher_connection import scan,paired
from ln31_renewal_cycle_connection import LN31RenewalCycleReceiver
from ln17_25_connection import LN1725Receiver

DAY=86400000
DT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
EX=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('old','i1'),('gate','<f4'),('p','<f4',(2,3)),('q','<f4',(2,))])
GEOM={'short':np.r_[0:7,11:92,112:132],'full':np.arange(170),'no_grid':np.r_[0:7,11:162]}
FIT_MODES=tuple(GEOM)+('episode','joint','control','autonomous','uncertain','entry_teacher','entry_exit_teacher')

@lru_cache(maxsize=None)
def source_cfg(file,fn=None):
    """Read literal original learner config; do not execute original scripts."""
    tree=ast.parse((R/'LN31'/file).read_text()); nodes=tree.body if fn is None else next(x.body for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==fn)
    node=next(x.value for x in nodes if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=='cfg' for y in x.targets))
    assert isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='dict'
    return {k.arg:ast.literal_eval(k.value) for k in node.keywords}

def deferred_fit(mode,x,y,w,*,source_complete=False):
    """Original LightGBM contract; this function is returned but never called here."""
    if mode in GEOM or mode in ('episode','joint'):
        cfg=source_cfg('study.py','fit') if mode in GEOM else source_cfg('episode_study.py','fit_ep');rounds=40
    else:
        cfg=source_cfg('exit_state_audit.py' if mode.startswith('entry_') else 'uncertain_state.py' if mode=='uncertain' else 'state_gap.py');rounds=48
    # Exact original learner call with a lazy Dataset, not construction or fit.
    dataset=lgb.Dataset(x,label=y,weight=w) if source_complete and len(y) else None
    args=inspect.signature(lgb.train).bind(cfg,dataset,num_boost_round=rounds) if dataset is not None else None
    return dict(callable=lgb.train,arguments=args,params=cfg,features=x,labels=y,weights=w,num_boost_round=rounds,fit_allowed=False,source_complete=source_complete,offline_only=mode.startswith('entry_'))

def basefeat(t,p):
    # Exact score/context expression from state_gap.py/uncertain_state.py.
    return np.column_stack([p,np.log(np.maximum(1e-9,p)),p[:,0]-p[:,1],np.sin(2*np.pi*(t%60000)/60000),np.cos(2*np.pi*(t%60000)/60000),np.sin(2*np.pi*(t%DAY)/DAY),np.cos(2*np.pi*(t%DAY)/DAY)]).astype('f4')

@lru_cache(maxsize=1)
def state_function():
    return func('LN31','state_gap.py','feat')

def state_features(t,f,p,q,history,side):
    if not len(history):return np.zeros((len(t),8),'f4')
    return state_function()(t,f,p,q,history,side)

def exit_features(t,q,a):
    """Exact offline exit-state audit transform. a: original reference ordinals."""
    if not len(a):return np.zeros((len(t),6),'f4')
    idx=np.searchsorted(a[:,2],t-2000,side='right')-1;k=np.maximum(0,idx);valid=idx>=0;closed=valid&(a[k,3]<=t)
    elapsed=np.where(closed,np.minimum(t-a[k,3],300000),0);hold=np.where(closed,np.minimum(a[k,3]-a[k,2],300000),0)
    oe=np.minimum(np.searchsorted(q['t'],a[k,3],side='left'),len(q)-1);oi=a[k,1]-1
    mark=np.where(a[k,4]>0,q['b'][oe]-q['a'][oi],q['b'][oi]-q['a'][oe]);mark=np.where(closed,mark,0)
    active=np.zeros(len(t),'f4')
    for j in range(10):
        k0=np.maximum(0,idx-j);active+=((idx>=j)&(a[k0,3]>t))
    return np.column_stack([closed,valid&~closed,np.log1p(elapsed),np.log1p(hold),np.clip(mark,-2000,2000),active]).astype('f4')

def state_bank(q,t,f,p,geom,epi):
    base=basefeat(t,p);j=np.searchsorted(q['t'],t,'right')-1
    assert np.all(j>=0)
    ad=func('LN30','research.py','admit',jit=True);ix=ad(t,p.max(1),.0884649157524108,1500);ds=np.where(p[ix,0]>=p[ix,1],1,-1)
    window=func('LN31','uncertain_state.py','window',jit=True);feat=func('LN31','uncertain_state.py','features',dict(window=window))
    x={k:geom[:,c] for k,c in GEOM.items()};x.update(episode=epi,joint=np.column_stack([geom[:,GEOM['no_grid']],epi]),control=base,autonomous=np.column_stack([base,state_features(t,f,p,q,f[ix],ds)]),uncertain=np.column_stack([base,feat(t,p,q['b'][j],q['a'][j])]))
    assert all(np.isfinite(a).all() for a in x.values())
    return x

def original_policies(t,f,p,forecasts):
    """All archived executable geometry/episode/state/uncertainty policies.
    Never reselect thresholds. Teacher-only branches cannot emit proposals.
    """
    d=D('LN31');ad=func('LN30','research.py','admit',jit=True);pol={}
    def emit(name,v,threshold,cd):
        ix=ad(t,v.max(1),float(threshold),int(cd));pol[name]=dict(t=t[ix],f=f[ix],side=np.where(v[ix,0]>=v[ix,1],1,-1),score=v[ix].max(1),index=ix)
    for fn,scale,cd in [('ablation.csv',js(d/'calibration.json')['scale'],None),('episode_ablation.csv',js(d/'episode_selected.json')['scale'],1500)]:
        table=pd.read_csv(d/fn,float_precision='round_trip');keys=['mode','weight']+(['cooldown'] if cd is None else [])
        for k,g in table.groupby(keys,sort=False):
            mode,w=k[:2];c=cd if cd is not None else k[2];assert g.threshold.nunique()==1
            v=(1-w)*p/scale['base']+w*(p if mode=='base' else forecasts[mode])/scale[mode];emit(f'{fn}:{mode}:{w}:{c}',v,g.threshold.iloc[0],c)
    for mode,g in pd.read_csv(d/'state_ablation.csv',float_precision='round_trip').groupby('mode',sort=False):
        if mode not in ('control','autonomous','unrestricted'):continue
        assert g.threshold.nunique()==1;emit('state:'+mode,p if mode=='unrestricted' else forecasts[mode],g.threshold.iloc[0],1500)
    sel=js(d/'uncertain_selected.json')
    for w,g in pd.read_csv(d/'uncertain_ablation.csv',float_precision='round_trip').groupby('weight',sort=False):
        assert g.threshold.nunique()==1;v=(1-w)*p/sel['base_scale']+w*forecasts['uncertain']/sel['state_scale'];emit(f'uncertain:{w}',v,g.threshold.iloc[0],1500)
    return pol

def labels(f,refs):
    """Exact original historical side-specific ±1 second label and distances."""
    ys=[];dist=[]
    for sign in (1,-1):
        r=refs[refs[:,4]==sign,2]
        if not len(r):dd=np.full(len(f),np.iinfo('i8').max,dtype='i8')
        else:
            j=np.searchsorted(r,f);dd=np.minimum(abs(f-r[np.maximum(j-1,0)]),abs(f-r[np.minimum(j,len(r)-1)]))
        ys.append(dd<=1000);dist.append(dd)
    return np.column_stack(ys),np.minimum(*dist)

def original_sample(m,t,f,q,refs,*,state_rng=None):
    y,near=labels(f,refs);cal=func('LN30','research.py','cal',dict(DAY=DAY))(t,f);rng=np.random.default_rng(3101+m);rng.integers(1,len(q),len(refs))
    pr=np.where(y.any(1),.45,np.where(near<=5000,.12,.012 if m<5 else .12));sel=(~cal)&(rng.random(len(t))<pr)
    out=dict(y=y,cal=cal,geometry_selected=sel,geometry_weight=1/pr)
    if m>=5:
        if state_rng is None:raise ValueError('original single RNG stream seeded 3129 must be supplied in month order')
        pr=np.where(y.any(1),.65,.15);out.update(state_selected=(~cal)&(state_rng.random(len(t))<pr),state_weight=1/pr)
    return out

def reference_rows(archives,m):
    pins=js(D('LN31')/'source_pins.json');z=next(Path(archives).glob('R9_JAN_*OUTCOME*20261122.zip' if m==1 else 'R9_FEB_SEP_*OUTCOME*20261122.zip'))
    assert hashlib.file_digest(z.open('rb'),'sha256').hexdigest()==pins[z.name]
    with zipfile.ZipFile(z) as zz:
        n=next(n for n in zz.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'2026-{m:02}/' in n));a=pd.read_csv(zz.open(n),usecols=['original_row','entry_quote_ordinal','entry_time_msc','exit_time_msc','side']).sort_values(['entry_time_msc','entry_quote_ordinal','original_row']);a['side']=a.side.map({'BUY':1,'SELL':-1})
    return a[['original_row','entry_quote_ordinal','entry_time_msc','exit_time_msc','side']].to_numpy('i8')

def original_reference_inputs(m,tape,archives,expert=None,state_rng=None):
    """Exact original full-domain inputs; fail closed if expert/tape not pinned.
    No synthetic May–September substitute, no fitted model changes.
    """
    pins=js(D('LN31')/'source_pins.json');tape=Path(tape);assert hashlib.file_digest(tape.open('rb'),'sha256').hexdigest()==pins[f'LN_FULL_RECONSTRUCTION/month{m:02}.bin'];q=np.memmap(tape,dtype=DT,mode='r');refs=reference_rows(archives,m);tq=q['t'];assert np.array_equal(tq[refs[:,1]-1],refs[:,2])
    if m<5:
        ids=np.r_[0,np.flatnonzero(tq[1:]//1000!=tq[:-1]//1000)+1];t=tq[ids];j=np.searchsorted(tq,t,'right');ok=j<len(q);ids,t,f=ids[ok],t[ok],tq[j[ok]];p=None
    else:
        if expert is None:raise FileNotFoundError(f'LN29/work/expert{m:02}.bin')
        expert=Path(expert);assert hashlib.file_digest(expert.open('rb'),'sha256').hexdigest()==pins[f'LN29/work/expert{m:02}.bin'];a=np.fromfile(expert,EX);t,f,p=a['t'],a['f'],a['q'];ids=np.searchsorted(tq,t,'right')-1;assert np.array_equal(tq[ids],t)
    sample=original_sample(m,t,f,q,refs,state_rng=state_rng);sel=sample['geometry_selected'];ix=ids[sel] if m<5 else ids
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);(root/'q.bin').symlink_to(tape.resolve());g=scan(root,'quote_geometry',ix,170);e=scan(root,'episode',ix,156)
    if m<5:
        x={k:g[:,c] for k,c in GEOM.items()};x.update(episode=e,joint=np.column_stack([g[:,GEOM['no_grid']],e]));return dict(month=m,refs=refs,features=x,geometry_y=sample['y'][sel],geometry_weight=sample['geometry_weight'][sel],geometry_candidates=len(t),geometry_selected=int(sel.sum()),fit_called=False)
    x=state_bank(q,t,f,p,g,e);teacher=np.column_stack([x['control'],state_features(t,f,p,q,refs[:,2],refs[:,4])]);x.update(entry_teacher=teacher,entry_exit_teacher=np.column_stack([teacher,exit_features(t,q,refs)]));return dict(month=m,refs=refs,t=t,f=f,base=p,features=x,**sample,fit_called=False)

def early_geometry(q):
    """Original 1-second Jan–Apr source clock, not the LN29 expert clock."""
    qt=q['t'];ids=np.r_[0,np.flatnonzero(qt[1:]//1000!=qt[:-1]//1000)+1];t=qt[ids];j=np.searchsorted(qt,t,'right');ok=j<len(q);ids,t,f=ids[ok],t[ok],qt[j[ok]]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);q.tofile(root/'q.bin');g=scan(root,'quote_geometry',ids,170);e=scan(root,'episode',ids,156)
    x={k:g[:,c] for k,c in GEOM.items()};x.update(episode=e,joint=np.column_stack([g[:,GEOM['no_grid']],e]));return t,f,x

class NativeLearningInputs:
    """Original input contracts over each independently observed native book.
    A bounded witness is not an authorized fit. Original historical cache
    reproduction is a separate optional path and never a native dependency.
    """
    def __init__(self,month,q,journal,*,later=None):
        self.month=month;self.q=q;self.journal=journal;self.later=later;self.batches={}
        if month<5:t,f,x=early_geometry(q)
        elif later is not None:t,f,x=later.t,later.f,later.x
        else:raise ValueError('May–September require direct LN29 parent expert stream')
        self.t,self.f,self.x=t,f,x
        self.cal=func('LN30','research.py','cal',dict(DAY=DAY))(t,f)
        for b in range(3):
            y,near,known,ready=journal.labels(b,t,f);gp=np.where(y.any(1),.45,np.where(near<=5000,.12,.012 if month<5 else .12));sp=np.where(y.any(1),.65,.15)
            gr=np.random.default_rng(3101+month);gr.integers(1,len(q),len(journal.references(b)));gs=gr.random(len(t))<gp
            self.batches[b]=dict(y=y,near=near,known=known,ready=ready,gp=gp,sp=sp,gs=gs)
    def read(self,b,s,cutoff_ms,*,state_draws=None):
        z=self.batches[b];valid=z['known'][:,s]&(z['ready'][:,s]<cutoff_ms);jobs={};x=self.x.copy()
        if self.month>=5:x.update(self.later.books[b]['offline'])
        # The original state sampler uses one seeded stream in month order.
        # Full preparation supplies these draws from the native month sequence;
        # a local diagnostic is explicitly not a full historical sample.
        ss=None
        if self.month>=5:
            if state_draws is None:state_draws=np.random.default_rng(3129).random(len(self.t))
            if len(state_draws)!=len(self.t):raise ValueError('state sampling draw count')
            ss=np.asarray(state_draws)<z['sp']
        for mode,v in x.items():
            g=mode in GEOM or mode in ('episode','joint');prob=z['gp'] if g else z['sp'];sel=valid&~self.cal&(z['gs'] if g else ss)
            xx=v[sel];yy=z['y'][sel,s];ww=1/prob[sel]
            jobs[mode]=dict(features=xx,labels=yy,maturity=z['ready'][sel,s],source_book=b,recipient_side=s,fit_allowed=False,source_complete=False,weight=ww,original_contract=deferred_fit(mode,xx,yy,ww,source_complete=True),native_sample=True,full_historical_population=False,unknown_excluded=True)
        return jobs

class LN31CompleteReceiver:
    """One LN31 family connection. Preserve separate reference/teacher domains."""
    def __init__(self,parent,journal=None):
        self.parent=parent;self.journal=journal;self.renewal=LN31RenewalCycleReceiver(parent,journal=journal);self.routes={};self.books={};self.streams={}
    def connect(self):
        q=self.parent.q;a,p=self.parent.parent_expert;t,f=a['t'],a['f'];self.t,self.f=t,f
        j=np.searchsorted(q['t'],t,'right')-1;assert np.all(q['t'][j]==t)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);q.tofile(root/'q.bin');g=scan(root,'quote_geometry',j,170);e=scan(root,'episode',j,156)
        self.x=x=state_bank(q,t,f,p,g,e)
        # Preserve raw frozen score arrays for existing downstream reference
        # consumers; original LN31 policies themselves used float32 forecasts.
        self.forecasts={k:paired('LN31','state_'+k if k in ('control','autonomous') else k,v) for k,v in x.items()}
        self.streams={'LN31_'+k:(t,f,v,self.forecasts[k]) for k,v in x.items()}
        self.policies=original_policies(t,f,p,{k:v.astype('f4') for k,v in self.forecasts.items()})
        self.renewal_receipt=self.renewal.connect()
        # Teacher states are strictly offline. Restrict prior reference history to
        # observations already matured at the candidate, with a per-row clock.
        src=LN1725Receiver(self.parent.front)
        for b in range(3):
            refs=self.journal.references(b) if self.journal is not None else src.references(b);y,near=labels(f,refs);known=np.zeros_like(y);ready=np.full(y.shape,-1,'i8');teacher=np.zeros((len(t),8),'f4');ex=np.zeros((len(t),6),'f4')
            for i,(now,fill) in enumerate(zip(t,f)):
                # Only complete observed book-side positives; no negatives from
                # missing events or incomplete opportunity coverage.
                for s,sign in enumerate((1,-1)):
                    hit=refs[(refs[:,4]==sign)&(abs(refs[:,2]-fill)<=1000)&(now<refs[:,3])&(fill<=refs[:,3])]
                    if len(hit)==1:known[i,s]=True;ready[i,s]=hit[0,5]
                past=refs[refs[:,5]<=now]
                if len(past):
                    teacher[i]=state_features(t[i:i+1],f[i:i+1],p[i:i+1],q,past[:,2],past[:,4])[0];rr=past[:,:5].copy();rr[:,1]+=1;ex[i]=exit_features(t[i:i+1],q,rr)[0]
            if self.journal is not None:y,near,known,ready=self.journal.labels(b,t,f)
            te=np.column_stack([x['control'],teacher]);self.books[b]=dict(y=y,near=near,known=known,ready=ready,offline={'entry_teacher':te,'entry_exit_teacher':np.column_stack([te,ex])})
        if self.journal is not None:self.learning=NativeLearningInputs(self.parent.front.month,q,self.journal,later=self)
        for key,lane in self.parent.lanes.items():
            b,s=lane['source'];pack=[]
            for path in lane['paths']:
                cutoff=path['snapshots']['LN27']['candidate_fill_ms'];i=np.searchsorted(t,cutoff,'left')-1
                if i<0 or f[i]>cutoff:continue
                policy={}
                for name,v in self.policies.items():
                    k=np.searchsorted(v['t'],cutoff,'left')-1
                    if k>=0 and v['f'][k]<=cutoff:policy[name]=(int(v['t'][k]),int(v['f'][k]),int(v['side'][k]),float(v['score'][k]))
                pack.append(dict(identity=path['identity'],ready_ms=path['ready_ms'],candidate=int(i),features={k:v[i] for k,v in x.items()},forecasts={k:float(v[i,s]) for k,v in self.forecasts.items()},policies=policy))
            self.routes[key]=dict(source=(b,s),paths=pack)
        return dict(original_forecast_modes=list(self.forecasts),original_policy_variants=len(self.policies)+len(self.renewal.policies),renewal_cycle=self.renewal_receipt,state_policy_variants=len(self.policies),recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),path_deliveries=sum(len(v['paths']) for v in self.routes.values()),native_known_labels={str(b):int(v['known'].sum()) for b,v in self.books.items()},native_admission_journal_connected=self.journal is not None,native_known_negatives={str(b):int((v['known']&~v['y']).sum()) for b,v in self.books.items()},native_negative_population_complete=False,offline_teachers_not_runtime=True,fit_called=False,authority_changed=False)
    def read(self,key,cutoff_ms,*,state_draws=None):
        b,s=self.routes[key]['source'];z=self.books[b]
        if self.journal is not None:jobs=self.learning.read(b,s,cutoff_ms,state_draws=state_draws)
        else:
            valid=z['known'][:,s]&(z['ready'][:,s]<cutoff_ms);x={**self.x,**z['offline']};jobs={}
            for mode in FIT_MODES:
                jobs[mode]=dict(features=x[mode][valid],labels=z['y'][valid,s],maturity=z['ready'][valid,s],source_book=b,recipient_side=s,fit_allowed=False,source_complete=False,weight=None,original_contract=deferred_fit(mode,x[mode][valid],z['y'][valid,s],None))
        return dict(learners=jobs,renewal_cycle=self.renewal.read(key,cutoff_ms))
