"""LN35 original economic, adaptive feedback and fixed-clock correction contracts.
Source quote probes are not Actual positions. No fitting, online feedback update,
new trading authority or source mutation in this receiver.
"""
import ast, inspect, tempfile
from pathlib import Path
from math import exp, log
import numpy as np
import pandas as pd
from ln26_29_connection import W,R,D,func,predict,js
from ln34_45_connection import ROW35,execute
from ln32_complete_connection import DAY
import lightgbm as lgb

MODELS=('market','virtual','state_specific','state_blend','fast_blend')
FEEDBACK=('feedback_1h','feedback_8h','feedback_8h_strict')

def original_cfg():
    tree=ast.parse((R/'LN35/research.py').read_text())
    fit=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fit')
    cfg=next(n.value for n in fit.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cfg' for t in n.targets))
    return {k.arg:ast.literal_eval(k.value) for k in cfg.keywords}

def original_forecast(a):
    x=a['x'];s=a['state'];d=D('LN35')
    mc=predict(d/'market_common.txt',x[:,:32]);md=predict(d/'market_contrast.txt',x[:,:32]);fc=predict(d/'full_common.txt',x);fd=predict(d/'full_contrast.txt',x)
    sd=np.empty(len(x),'f4')
    for k in range(4):
        mask=s==k
        if mask.any():sd[mask]=predict(d/f'state{k}.txt',x[mask])
    fast=predict(d/'fast.txt',x)
    return np.stack([np.column_stack([c+v,c-v]) for c,v in [(mc,md),(fc,fd),(fc,sd),(fc,.5*fd+.5*sd),(fc,.65*fd+.35*fast)]],1).astype('f4')

def original_scan(q,queries=None,*,adverse=False):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);q.tofile(root/'q')
        args=[root/'q',root/'out']
        if queries is not None:
            queries=np.unique(np.asarray(queries,'i8'));queries.tofile(root/'queries');args.extend([int(q['t'][-1]),root/'queries'])
        execute('ln35_adverse_scan' if adverse else 'ln35_profit_scan',*args)
        return np.fromfile(root/'out',ROW35)

def feedback_inputs(a,base,y,cutoff):
    """Exact original three variants. Do not invoke: feedback updates learning state."""
    assert base.shape==(len(a),5,2) and y.shape==(len(a),2,8)
    assert np.isfinite(base).all()
    b=func('LN35','adaptive.py','bucket',jit=True)
    adaptive=func('LN35','adaptive.py','adaptive',dict(bucket=b,exp=exp,log=log),jit=True)
    yy=y.copy();yy[a['fill']+32000>=cutoff]=np.nan
    options=((3600000.,64.,.7),(28800000.,128.,.7),(28800000.,128.,0.))
    result={}
    for n,opt in zip(FEEDBACK,options):
        args=(a['t'],a['fill'],a['x'],a['state'],yy,base,*opt)
        result[n]=dict(callable=adaptive,arguments=inspect.signature(adaptive.py_func).bind(*args),fit_allowed=False)
    return result

def fixed_correction(t,query,base,prior_t,prior_feedback,side,*,independent_heads=None):
    """Original integrate.py exact causal <=2s lookup and all 17 fixed-time arms.
    Only returns counterfactual side arrays. Never changes admission or account."""
    t=np.asarray(t,'i8');side=np.asarray(side,'i1');assert np.array_equal(query['t'],t)
    assert base.shape==(len(query),5,2) and len(side)==len(t)
    prior=np.searchsorted(prior_t,t,'right')-1
    safe=(prior>=0)&(t-prior_t[np.maximum(prior,0)]<=2000) if len(prior_t) else np.zeros(len(t),bool)
    fb=base[:,1].copy();fb[safe]=prior_feedback[prior[safe]]
    # Use original direct model predictions, not the rounded sums/differences
    # of the five float32 score streams (integrate.py uses these directly).
    d=D('LN35');x=query['x'];state=query['state']
    if independent_heads is None:
        fc=predict(d/'full_common.txt',x);fd=predict(d/'full_contrast.txt',x);fast=predict(d/'fast.txt',x);sd=np.zeros(len(query))
        for k in range(4):
            mask=state==k
            if mask.any():sd[mask]=predict(d/f'state{k}.txt',x[mask])
    else:
        # Recipient-specific forecasts supplied by the separately authorized
        # training executor. No frozen reference model on an adverse bank.
        fc,fd,sd,fast=[np.asarray(independent_heads[n]) for n in ('full_common','full_contrast','state_contrast','fast')]
        if any(v.shape!=(len(query),) or not np.isfinite(v).all() for v in (fc,fd,sd,fast)):raise ValueError('incomplete independent heads')
    fb=np.column_stack([fc+fd,fc-fd]);fb[safe]=prior_feedback[prior[safe]]
    score=np.column_stack([fd,.5*fd+.5*sd,.65*fd+.35*fast,.5*fd+.25*(fb[:,0]-fb[:,1])]);out={'original':side.copy()}
    for k,n in enumerate(('virtual','state_blend','fast_blend','feedback_blend')):
        for th in (.05,.15,.30,.50):
            s=side.copy();v=score[:,k];flip=(v*s<0)&(2*np.abs(v)>=th);s[flip]=-s[flip];out[f'{n}_{th:g}']=s
    return out

class LN35Receiver:
    def __init__(self,q,month,journal,routes,source_rows=None):
        self.q=q;self.month=month;self.journal=journal;self.routes=routes;self.source_rows=source_rows
    def connect(self):
        q=self.q;cut=int(q['t'][-1]);a=self.source_rows if self.source_rows is not None else original_scan(q);self.a=a;self.base=original_forecast(a)
        self.reference_y=a['y'].copy();self.reference_y[a['fill']+32000>=cut]=np.nan
        # Reference economic opportunity probes and native settled-path identity
        # are distinct. Exact original decision/fill clock only, no nearest join.
        qt=q['t'];groups={}
        for r in self.journal.records:
            f=int(r['fill']);ready=int(r['ready']);b=int(r['identity'][1]);s=int(r['identity'][2])
            if not 0<f<ready<len(q) or qt[f-1]>=qt[f]:continue
            key=(int(r['identity'][0]),b);g=groups.setdefault(key,{});g[s]=r
        query=np.array(sorted({int(qt[int(v['fill'])-1]) for g in groups.values() for v in g.values()}),'i8')
        self.native=original_scan(q,query) if len(query) else np.empty(0,ROW35)
        self.adverse=original_scan(q,query,adverse=True) if len(query) else np.empty(0,ROW35)
        assert np.array_equal(self.native['t'],self.adverse['t']) and np.array_equal(self.native['fill'],self.adverse['fill'])
        assert np.array_equal(self.native['x'][:,:32],self.adverse['x'][:,:32]) and np.array_equal(self.native['y'],self.adverse['y'],equal_nan=True)
        t=self.native['t'];f=self.native['fill'];pos={int(v):i for i,v in enumerate(t)}
        self.books={b:dict(y=np.full((len(t),2,8),np.nan,'f4'),maturity=np.full((len(t),2),-1,'i8')) for b in range(3)}
        # Require unique originating trade per exact book/fill before any
        # pair can be constructed; do not combine different Actual identities.
        seen={}
        for (identity,b),g in groups.items():
            k=int(next(iter(g.values()))['fill']);seen.setdefault((b,k),set()).add(identity)
        for (identity,b),g in groups.items():
            if len(seen[b,int(next(iter(g.values()))['fill'])])!=1:continue
            if b!=0 and set(g)!={0,1}:continue
            for s,r in g.items():
                k=int(r['fill']);i=pos.get(int(qt[k-1]));ready=int(qt[int(r['ready'])]);due=int(qt[k])+32000
                if i is None or f[i]!=qt[k] or due>=cut or not np.isfinite(self.native['y'][i,s]).all():continue
                # Actual original 30s mark needs the first quote at or after
                # the horizon to have actually been observed before settlement.
                end=int(np.searchsorted(qt,qt[k]+30000,'left'))
                if b==0 and int(r['exit'])<end:continue
                z=self.books[b];z['y'][i,s]=self.native['y'][i,s];z['maturity'][i,s]=max(ready,due)
        # Separate native destructive objective from signed price observations;
        # never apply a frozen profit forecast as a learned Loss bank.
        self.signed_loss=self.books[2]['y'].copy()
        loss=self.books[2]['y'];loss[:,:,:6]*=-1;loss[:,:,6]=-self.signed_loss[:,:,7];loss[:,:,7]=-self.signed_loss[:,:,6]
        admit=func('LN35','research.py','admit',jit=True);self.reference_policies={}
        for n,g in js(D('LN35')/'settings.json').items():
            if not isinstance(g,dict) or 'model' not in g:continue
            v=self.base[:,MODELS.index(g['model'])];ix=admit(a['t'],v.max(1),g['threshold'],g['cooldown_ms']);self.reference_policies[n]=dict(t=a['t'][ix],f=a['fill'][ix],side=np.where(v[ix,0]>=v[ix,1],1,-1),reference_only=True)
        self.reference_feedback=feedback_inputs(a,self.base,self.reference_y,cut)
        self.feedback_policy_settings={n:v for n,v in js(D('LN35')/'feedback_settings.json').items() if isinstance(v,dict)}
        return dict(reference_rows=len(a),reference_complete_pairs=int(np.isfinite(self.reference_y).all((1,2)).sum()),reference_policy_variants=len(self.reference_policies),reference_feedback_variants=len(self.reference_feedback),feedback_policy_variants=len(self.feedback_policy_settings),native_query_rows=len(t),native_known_sides={str(b):int(np.isfinite(z['y']).all(2).sum()) for b,z in self.books.items()},native_paired_rows={str(b):int(np.isfinite(z['y']).all((1,2)).sum()) for b,z in self.books.items()},independent_adverse_feature_rows=len(self.adverse),recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),fit_called=False,feedback_updated=False,authority_changed=False)
    def read(self,key,cutoff):
        b,s=self.routes[key];z=self.books[b];known=np.isfinite(z['y'][:,s]).all(1)&(z['maturity'][:,s]<cutoff)
        return dict(features=(self.adverse if b==2 else self.native)['x'][known],labels=z['y'][known,s],maturity=z['maturity'][known,s],source_book=b,source_side=s,fit_allowed=False)
    def native_feedback(self,book,base,cutoff):
        # base must be a future independently trained forecast bank, not archived frozen predictions.
        z=self.books[book];y=z['y'].copy();y[z['maturity']>=cutoff]=np.nan
        return feedback_inputs(self.adverse if book==2 else self.native,base,y,cutoff)
    def feedback_policies(self,forecasts):
        """Original nine adaptive policy consumers; forecasts are required inputs.
        No feedback computation, calibration or active admission occurs here."""
        forecasts=np.asarray(forecasts);a=self.a
        if forecasts.shape!=(len(a),3,2) or not np.isfinite(forecasts).all():raise ValueError('complete independent adaptive forecasts required')
        admit=func('LN35','research.py','admit',jit=True);out={}
        for n,g in self.feedback_policy_settings.items():
            family=next(f for f in sorted(FEEDBACK,key=len,reverse=True) if n.startswith(f+'_'));v=forecasts[:,FEEDBACK.index(family)];ix=admit(a['t'],v.max(1),g['threshold'],g['cooldown_ms']);out[n]=dict(t=a['t'][ix],f=a['fill'][ix],side=np.where(v[ix,0]>=v[ix,1],1,-1),reference_only=True)
        return out
    def fixed_parent_reference(self):
        if self.month<5:return {}
        result={};cut=int(self.q['t'][-1])
        for name,file in [('ln33',D('LN33')/f'forward_1_{self.month:02}.csv.gz'),('ln34',D('LN34')/f'economic_only_{self.month:02}.csv.gz')]:
            parent=pd.read_csv(file);t=parent.decision_time_msc.to_numpy('i8');f=parent.fill_time_msc.to_numpy('i8');s=parent.side.to_numpy('i1');mask=(t>=self.q['t'][0])&(f<cut);t,f,s=t[mask],f[mask],s[mask]
            if not len(t):continue
            a=original_scan(self.q,t);assert np.array_equal(a['t'],t) and np.array_equal(a['fill'],f)
            base=original_forecast(a)
            result[name]=dict(query=a,base=base,side=s,callable=fixed_correction,arguments_without_future_feedback=(t,a,base),reference_only=True,policy_variants=17)
        return result

def prepare_learning(receivers,book,cutoff):
    """Original RNG 3501, blocks, 6.5% sampler, nine heads, original rounds.
    Full original 1–9 month fit required before authorization; subset is diagnostic.
    """
    rr=sorted(receivers,key=lambda r:r.month);assert len({r.month for r in rr})==len(rr)
    rng=np.random.default_rng(3501);xx=[];yy=[];ss=[];mm=[];cal=[]
    blocks=func('LN35','research.py','blocks',dict(DAY=DAY));cfg=original_cfg()
    for r in rr:
        a=r.a if book is None else r.adverse if book==2 else r.native
        if book is None:y=r.reference_y;ready=np.repeat((a['fill']+32000)[:,None],2,axis=1)
        else:y=r.books[book]['y'];ready=r.books[book]['maturity']
        tr,ca,di=blocks(a);ix=tr&(rng.random(len(a))<.065)&np.isfinite(y).all((1,2))&(ready<cutoff).all(1)
        xx.append(a['x'][ix]);yy.append(y[ix]);ss.append(a['state'][ix]);mm.append(ready[ix].max(1));cal.append(dict(month=r.month,t=a['t'],fill=a['fill'],cal=ca,diagnostic=di,signed_oriented_labels=y,ready=ready))
    x=np.concatenate(xx);y=np.concatenate(yy)/100;s=np.concatenate(ss);ready=np.concatenate(mm)
    reward=.6*y[:,:,3]+.4*y[:,:,5];contrast=(reward[:,0]-reward[:,1])/2;common=reward.mean(1);short=(y[:,0,1]-y[:,1,1])/2
    jobs={};all_=np.ones(len(x),bool)
    def add(n,f,target,mask,rounds):
        features=f[mask];labels=np.clip(target[mask],-5,5);maturity=ready[mask]
        ds=lgb.Dataset(features,label=labels) if len(labels) else None
        jobs[n]=dict(features=features,labels=labels,maturity=maturity,params=cfg,rounds=rounds,callable=lgb.train,arguments=inspect.signature(lgb.train).bind(cfg,ds,num_boost_round=rounds) if ds is not None else None,fit_allowed=False)
    for n,f in [('market',x[:,:32]),('full',x)]:
        add(n+'_contrast',f,contrast,all_,48);add(n+'_common',f,common,all_,32)
    for k in range(4):add('state'+str(k),x,contrast,s==k,40)
    add('fast',x,short,all_,40)
    return dict(jobs=jobs,calibration_inputs=cal,calibration_callable=calibrate,full_original_month_set=tuple(r.month for r in rr)==tuple(range(1,10)),source_book=book,fit_allowed=False)


def calibrate(batches,forecasts,reference_times,adaptive=False):
    """Deferred original pooled volume calibration; no changes to frozen policies.
    Must receive all source months and independent eligible forecast arrays.
    """
    if tuple(b['month'] for b in batches)!=tuple(range(1,10)) or len(forecasts)!=9 or len(reference_times)!=9:raise ValueError('full original LN35 population required')
    admit=func('LN35','research.py','admit',jit=True);cap=sum(int(((t//DAY%5==0)&(t%DAY>=120000)&(t%DAY<DAY-32000)).sum()) for t in reference_times)
    if cap<=0:raise ValueError('no calibration reference')
    models=FEEDBACK if adaptive else MODELS;ratios=(.5,1.,'positive') if adaptive else (.25,.5,1.,1.15);result={}
    for k,name in enumerate(models):
        scores=[np.ascontiguousarray(p[:,k].max(1)) for p in forecasts]
        if any(len(s)!=len(b['t']) or not len(s) or not np.isfinite(s).all() for b,s in zip(batches,scores)):raise ValueError('incomplete forecast population')
        for ratio in ratios:
            lo=min(float(s.min()) for s in scores)-1;hi=max(float(s.max()) for s in scores)+1
            if ratio=='positive':hi=0.
            else:
                target=cap*ratio if adaptive else round(cap*ratio)
                for _ in range(20):
                    th=(lo+hi)/2;n=sum(int(b['cal'][admit(b['t'],s,th,1500)].sum()) for b,s in zip(batches,scores));lo,hi=(th,hi) if n>target else (lo,th)
            result[name,ratio]=dict(threshold=float(hi),cooldown_ms=1500)
    return result


def prepare_recipient_learning(receivers,key,cutoff):
    """Bind the original paired heads to a specific recipient/teacher origin.
    Pair-dependent heads retain both sides of the same origin; the caller owns
    each recipient's separately learned bank, not one shared state."""
    if not receivers:raise ValueError('missing receivers')
    sources=[r.routes[key] for r in receivers];assert all(tuple(v)==tuple(sources[0]) for v in sources)
    b,s=map(int,sources[0]);packet=prepare_learning(receivers,b,cutoff);packet.update(recipient_origin=key,source_side=s)
    return packet
