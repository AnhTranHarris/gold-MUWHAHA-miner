"""LN32 original corrective lookback: all four cycles, frozen policy consumers,
book-owned matured learning populations and explicit cross-fit dependency.
No fit, model replacement, threshold recalibration or authority change.
"""
import ast, inspect, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
import lightgbm as lgb
from ln26_29_connection import W,R,D,func,run,predict,js

DAY=86400000
RAW=np.dtype([('entry','<i8'),('ready','<i8'),('b','<i4'),('a','<i4'),('end','<f4',(2,)),('mfe','<f4',(2,)),('mae','<f4',(2,)),('u','<f4',(2,))])
MODES=('economic','weighted','posterior','posteriorfast')
TAGS=('', 'fast')
WINDOWS={'':(15000,120000),'fast':(5000,30000)}

def original_cfg():
    tree=ast.parse((R/'LN32'/'fit.py').read_text())
    node=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cfg' for t in n.targets))
    return {k.arg:ast.literal_eval(k.value) for k in node.keywords}

def job(x,y,w,ready,params,rounds):
    assert len(x)==len(y)==len(w)==len(ready)
    assert np.isfinite(x).all() and np.isfinite(w).all()
    ds=lgb.Dataset(x,label=y,weight=w) if len(y) else None
    return dict(features=x,labels=y,weights=w,maturity=ready,callable=lgb.train,arguments=inspect.signature(lgb.train).bind(params,ds,num_boost_round=rounds) if ds is not None else None,params=params,rounds=rounds,fit_allowed=False)

class LN32Receiver:
    def __init__(self,parent,journal=None):
        self.parent=parent;self.journal=journal;self.q=parent.q;self.month=parent.front.month
        a,p=parent.parent_expert;self.t=a['t'];self.f=a['f'];self.p=np.asarray(p,'f4')
        self.routes={k:v['source'] for k,v in parent.lanes.items()};self.streams={};self.books={};self.reference=None;self.raw={};self.adjud={};self.features={};self.forecasts={};self.policies={}
    def connect(self):
        q,t,f,p=self.q,self.t,self.f,self.p
        assert len(t)>0 and np.all(np.diff(t)>0) and np.all(t<f)
        j=np.searchsorted(q['t'],t,'right')-1;assert np.all(j>=0) and np.array_equal(q['t'][j],t)
        self.bid=q['b'][j];self.ask=q['a'][j]
        self.base=func('LN32','fit.py','basefeat',dict(DAY=DAY))(t,p)
        self.cal=func('LN30','research.py','cal',dict(DAY=DAY))(t,f)
        self.state=func('LN32','posterior.py','state',jit=True)
        adf=func('LN32','posterior.py','adjud_features')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);q.tofile(root/'q.bin');c=np.empty(len(t),dtype=[('t','<i8'),('p','<f4',(2,))]);c['t']=t;c['p']=p;c.tofile(root/'c.bin')
            z=run('ln_later_corrective',[root/'q.bin',root/'c.bin'],np.dtype('f4')).reshape(len(t),216)
            for k,mode in enumerate(MODES[:2]):
                self.features[mode]=np.column_stack([self.base,z[:,np.arange(216).reshape(-1,2,9)[:,k,:].ravel()]]).astype('f4')
            for tag in TAGS:
                path=root/'raw.bin';run('ln_later_corrective',[root/'q.bin',root/'c.bin',path]+(['fast'] if tag else []),np.dtype('f4'))
                r=np.fromfile(path,RAW).reshape(len(t),3);self.raw[tag]=r;self.adjud[tag]={};v=np.zeros((len(t),3,2),'f4')
                for h in range(3):
                    for d in range(2):
                        x=adf(t,p,r[:,h],h,d);self.adjud[tag][h,d]=x
                        a,b=[predict(D('LN32')/f'adjudicator{tag}_fold{k}.txt',x).astype('f4') for k in range(2)]
                        v[:,h,d]=(a+b)*.5
                self.features['posterior'+tag]=self.posterior_features(tag,v)
        for mode,x in self.features.items():
            v=np.column_stack([predict(D('LN32')/f'{mode}{s}.txt',x) for s in range(2)]).astype('f4')
            self.forecasts[mode]=v;self.streams['LN32_'+mode]=(t,f,x,v)
        cal=js(D('LN32')/'calibration.json');scales=cal['scales'];ab=pd.read_csv(D('LN32')/'ablation.csv');admit=func('LN30','research.py','admit',jit=True)
        for (mode,mix),rows in ab.groupby(['mode','mix'],sort=False):
            th=rows.threshold.unique();assert len(th)==1
            v=p/scales['base'] if mode=='base' else (1-mix)*p/scales['base']+mix*self.forecasts[mode]/scales[mode]
            ix=admit(t,v.max(1),float(th[0]),1500);self.policies[mode,float(mix)]=dict(t=t[ix],f=f[ix],side=np.where(v[ix,0]>=v[ix,1],1,-1),score=v[ix].max(1),reference_only=True)
        if self.journal is not None:
            for b in range(3):
                y,near,known,ready=self.journal.labels(b,t,f);self.books[b]=dict(y=y,known=known,ready=ready,near=near)
        return dict(original_frozen_heads=12,original_policy_variants=len(self.policies),recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),candidate_rows=len(t),native_book_labels={str(b):int(v['known'].sum()) for b,v in self.books.items()},native_negative_labels={str(b):int((v['known']&~v['y']).sum()) for b,v in self.books.items()},fit_called=False,authority_changed=False,training_month_eligible=self.month in range(5,10),reference_only=True)
    def attach_original_reference(self,refs):
        """Independent original source-domain teacher, not any native book.
        Same-side local target expression in LN31/study.py; a bounded tape
        censors its final matching window. No historical cache dependency.
        """
        refs=np.asarray(refs,'i8');assert refs.ndim==2 and refs.shape[1]>=5 and np.all(np.diff(refs[:,2])>=0)
        y=np.zeros((len(self.f),2),bool);near=np.full(len(self.f),np.iinfo('i8').max,'i8')
        for d,sign in enumerate((1,-1)):
            a=refs[refs[:,4]==sign,2]
            if not len(a):continue
            j=np.searchsorted(a,self.f);dist=np.minimum(abs(self.f-a[np.maximum(j-1,0)]),abs(self.f-a[np.minimum(j,len(a)-1)]));y[:,d]=dist<=1000;near=np.minimum(near,dist)
        end=self.f+1000;qt=self.q['t'];idx=np.searchsorted(qt,end,'right');known=(idx<len(qt))&(self.f-1000>=qt[0]);ready=qt[np.minimum(idx,len(qt)-1)]
        self.reference=dict(y=y,near=near,known=np.repeat(known[:,None],2,axis=1),ready=np.repeat(np.where(known,ready,-1)[:,None],2,axis=1),reference_only=True,refs=refs)
        return self.reference
    def posterior_features(self,tag,v):
        r=self.raw[tag];z=self.state(self.t,self.p,np.ascontiguousarray(r['entry']),np.ascontiguousarray(r['ready']),np.stack([r['b'],r['a']],axis=-1),np.stack([r[k] for k in ('end','mfe','mae','u')],axis=2),v,self.bid,self.ask,*WINDOWS[tag])
        return np.column_stack([self.base,z]).astype('f4')
    def crossfit_features(self,tag,models):
        """Stage-two input must use book-specific opposite parity fitted models.
        Do not pass original frozen bank as newly trained native forecasts.
        This callable is deferred until independently authorized training.
        """
        if len(models)!=2:raise ValueError('two original parity folds required')
        v=np.zeros((len(self.t),3,2),'f4');fold=self.t//DAY%2
        for (h,d),x in self.adjud[tag].items():
            a,b=[mo.predict(x,num_threads=4).astype('f4') for mo in models]
            v[:,h,d]=np.where(self.cal,(a+b)*.5,np.where(fold==0,b,a))
        return self.posterior_features(tag,v)
    def read(self,key,cutoff):
        b,s=self.routes[key];z=self.books[b];valid=z['known'][:,s]&(z['ready'][:,s]<cutoff)
        return dict(source_book=b,source_side=s,features={m:x[valid] for m,x in self.features.items()},labels=z['y'][valid,s],maturity=z['ready'][valid,s],fit_allowed=False,reference_forecasts_only=True,training_month_eligible=self.month in range(5,10))

def prepare_learning(receivers,book,cutoff,*,crossfit_models=None):
    """Original May–September training order and sampling. Native book membership
    and maturity mask are independent of the preserved historical reference bank.
    Original pooled adjudicators retain direction in input; selectors independent.
    No train call. Posterior selector data require newly fitted parity models.
    """
    rr=sorted(receivers,key=lambda r:r.month)
    if not rr or any(r.month not in range(5,10) for r in rr) or len({r.month for r in rr})!=len(rr):raise ValueError('original LN32 May–Sep distinct month inputs required')
    cfg=original_cfg();out={'adjudicators':{},'selectors':{},'posterior_dependencies':{},'fit_allowed':False,'full_source_month_set':tuple(r.month for r in rr)==tuple(range(5,10)),'source_book':book,'domain':'original_historical_reference' if book is None else 'native_book'}
    for tag in TAGS:
        rng=np.random.default_rng(3232);data=[[],[]]
        for r in rr:
            z=r.reference if book is None else r.books[book];t=r.t;day=t//DAY;validday=(t%DAY>=140000)&(t%DAY<DAY-140000)
            for h in range(3):
                ready=r.raw[tag][:,h]['ready']
                for d in range(2):
                    prob=np.where(z['y'][:,d],.45,.07);sel=(~r.cal)&validday&(ready>0)&(rng.random(len(t))<prob)&z['known'][:,d]&(z['ready'][:,d]<cutoff)&(ready<cutoff)
                    for k in range(2):
                        ix=sel&(day%2==k);data[k].append((r.adjud[tag][h,d][ix],z['y'][ix,d],1/prob[ix],np.maximum(ready[ix],z['ready'][ix,d])))
        for k in range(2):
            x,y,w,rd=[np.concatenate(v) for v in zip(*data[k])];out['adjudicators'][tag,k]=job(x,y,w,rd,dict(cfg,num_leaves=48,seed=3232+k),40)
    for mode in MODES:
        rng=np.random.default_rng(3129);data=[[],[]];tag=mode[9:] if mode.startswith('posterior') else None
        if tag is not None and (crossfit_models is None or tag not in crossfit_models):
            out['posterior_dependencies'][mode]=dict(callable=LN32Receiver.crossfit_features,required_book=book,required_parity_folds=(0,1),mode=mode,fit_allowed=False);continue
        for r in rr:
            z=r.reference if book is None else r.books[book];t=r.t;pr=np.where(z['y'].any(1),.65,.15);ix=(~r.cal)&(rng.random(len(t))<pr)
            if tag is not None:ix&=(t%DAY>=140000)&(t%DAY<DAY-140000)
            x=r.features[mode] if tag is None else r.crossfit_features(tag,crossfit_models[tag])
            for d in range(2):
                s=ix&z['known'][:,d]&(z['ready'][:,d]<cutoff);data[d].append((x[s],z['y'][s,d],1/pr[s],z['ready'][s,d]))
        for d in range(2):
            x,y,w,rd=[np.concatenate(v) for v in zip(*data[d])];out['selectors'][mode,d]=job(x,y,w,rd,cfg,48)
    out['calibration_inputs']=[dict(month=r.month,t=r.t,f=r.f,cal=r.cal,base=r.p,labels=(r.reference if book is None else r.books[book]),refs=(r.reference['refs'] if book is None else r.journal.references(book))) for r in rr]
    out['calibration_callable']=calibrate_original
    return out


def calibrate_original(batches,forecasts):
    """Original fit.py:evalm 99th-percentile scaling, 22 bisections and
    all 13 original branches. Future authorized forecasts only; not called
    during connection. Inputs must span the original five-month population.
    """
    if tuple(b['month'] for b in batches)!=tuple(range(5,10)):
        raise ValueError('original five-month calibration population required')
    if len(forecasts)!=len(batches):raise ValueError('forecast population mismatch')
    a=[]
    for b,d in zip(batches,forecasts):
        known=b['labels']['known'].all(1);c=b['cal']&known
        if not c.any():raise ValueError('no mature calibration evidence')
        d=dict(d,base=b['base']);assert set(d)==set(MODES)|{'base'} and all(x.shape==b['base'].shape for x in d.values())
        a.append((b,c,d))
    scales={k:np.quantile(np.concatenate([d[k][c].ravel() for b,c,d in a]),.99) for k in a[0][2]}
    if any(not np.isfinite(x) or x<=0 for x in scales.values()):raise ValueError('unsupported scale')
    cap=sum(int((b['refs'][:,2]//DAY%5==0).sum()) for b,c,d in a)
    admit=func('LN30','research.py','admit',jit=True);out={}
    for mode in ('base',)+MODES:
        for mix in ((1.,) if mode=='base' else (.25,.5,1.)):
            vs=[(1-mix)*d['base']/scales['base']+mix*d[mode]/scales[mode] for b,c,d in a];lo=0.;hi=max(v.max() for v in vs)
            for _ in range(22):
                th=(lo+hi)/2;n=sum(len(admit(b['t'][c],v[c].max(1),th,1500)) for (b,c,d),v in zip(a,vs));lo,hi=(th,hi) if n>cap else (lo,th)
            out[mode,mix]=float(hi)
    return dict(scales=scales,thresholds=out,calibration_reference=cap,authority_changed=False)
