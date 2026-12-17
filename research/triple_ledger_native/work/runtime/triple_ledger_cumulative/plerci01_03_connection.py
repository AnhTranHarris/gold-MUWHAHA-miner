"""Original PLERCI01–03 model/recipient contracts, no training or authority.
Signed historical references and oriented mature comparator labels are separate.
The original sequential-budget prototype has no frozen bank.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import ctypes as C
import numpy as np
import lightgbm as lgb
from plerci_sequence_connection import P,I,ptr,G,E,LAT,cash,LGB_FIT
from plerci_recovery_connection import W,S,V,qload,restore,roles,group_weights,historical_source
from hft02_03_connection import DeferredCall
from h04_pretraining import original_defs
TH=original_defs(S/'fit.py',(),('TH',),dict(np=np))['TH']
STH=original_defs(S/'shock.py',(),('STH',),dict(np=np))['STH']
FIRST=C.CDLL(str(W/'plerci01_events_original.so'))
FIRST.events.argtypes=[P,I,P,P,I,P,P,P];FIRST.events.restype=None
FIRST.labels.argtypes=[P,I,P,P,I]+[P]*7;FIRST.labels.restype=None
WIDTH={'state':20,'geometry':60,'budget':65,'shock':83};OUT={'state':33,'geometry':33,'budget':36,'shock':48}

def scan(q,f,s,schedule):
    f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');n=len(f)
    j=np.full((n,6),-1,'i4');typ=np.full((n,6),-1,'i1');x=np.empty((n,6,36),'f4')
    FIRST.events(ptr(q),len(q),ptr(f),ptr(s),n,ptr(j),ptr(typ),ptr(x));u=j>=0;off=np.r_[0,np.cumsum(u.sum(1))].astype('i4');ids=np.repeat(np.arange(n,dtype='i4'),u.sum(1));j=j[u];typ=typ[u];x=x[u];geo=np.empty((len(j),24),'f4')
    G.geom(ptr(q),len(q),ptr(f),ptr(s),n,ptr(off),ptr(j),ptr(geo));now=q['t'][j];t=q['t'][schedule];k=np.searchsorted(schedule,j,'left');cad=[(k-np.searchsorted(t,now-w,'left')).astype('f4') for w in (1000,3000,7000,14000)]
    cad.append(np.minimum(30,np.where(k>0,(now-t[np.maximum(k-1,0)])*.001,30)).astype('f4'));X=np.column_stack([x,geo,*cad]).astype('f4')
    assert np.isfinite(X).all();return dict(j=j,typ=typ,X=X,ids=ids,off=off)

def arrivals(q,schedule,j):
    t=q['t'][schedule];now=q['t'][j];k=np.searchsorted(schedule,j,'right');n=len(t);next_t=t[np.minimum(k,n-1)];return np.column_stack([(k<n)&(next_t<=now+3000),(k<n)&(next_t<=now+7000),np.clip(np.searchsorted(t,now+7000,'right')-k,0,3)]).astype('f4')

def group(kind,typ):
    if kind in ('state','geometry'):return np.zeros(len(typ),'i1')
    return np.where(typ>=6,3,roles(typ)) if kind=='shock' else roles(typ)

class FrozenInitial:
    def __init__(self,month):
        self.month=month;self.banks={}
        if month==1:return
        for kind in WIDTH:
            if kind!='shock' and month>4:continue
            for r in range(4 if kind=='shock' else 3 if kind=='budget' else 1):
                for s in (0,1):
                    stem=f'm{month:02}_d{int(kind=="geometry")}_s{s}' if kind in ('state','geometry') else f'{kind}_m{month:02}_r{r}_s{s}'
                    paths=[S/f'{stem}_{name}' for name in ('head0.txt','head1.txt','partition.txt','leaf.npz')]
                    if not all(p.exists() for p in paths):raise FileNotFoundError(stem)
                    with np.load(paths[3],allow_pickle=False) as z:tab=dict(z)
                    self.banks[kind,r,s]=([lgb.Booster(model_file=str(p)) for p in paths[:3]],tab)
    def predict(self,kind,X,typ,side):
        keys=[k for k in self.banks if k[0]==kind]
        if not keys:return None
        X=np.ascontiguousarray(X[:,:WIDTH[kind]],'f4');out=np.zeros((len(X),OUT[kind]),'f4');g=group(kind,typ);seen=np.zeros(len(X),bool)
        for k in keys:
            _,r,s=k;use=(g==r)&(side==s);Z=X[use]
            if not len(Z):continue
            models,tables=self.banks[k];out[use,:2]=np.column_stack([m.predict(Z,num_threads=1) for m in models[:2]]);le=models[2].predict(Z,pred_leaf=True,num_threads=1);a=np.zeros((len(Z),OUT[kind]-2),'f4')
            for i in range(le.shape[1]):a+=tables[str(i)][le[:,i]]/le.shape[1]
            out[use,2:]=a;seen|=use
        assert seen.all() and np.isfinite(out).all();return out

def label_contract(kind,y,mark,opp=None):
    """Original fit.py, budget.py, shock.py target arithmetic. The caller
    explicitly identifies whether y is signed source or oriented comparator."""
    c,h=y[:,:3],y[:,3:6];d=c-h;b=np.minimum(c,0)-np.minimum(h,0)
    if kind in ('state','geometry'):
        g=d.min(1);hmin=h.min(1);cmin=c.min(1);dist=np.column_stack([y[:,6],y[:,7],y[:,9],g>0,y[:,8],hmin,cmin,hmin[:,None]<TH,cmin[:,None]<TH]);return g,b.min(1),y[:,6],dist.astype('f4')
    g=d.mean(1);hm=h.mean(1);cm=c.mean(1)
    if kind=='budget':
        assert opp.shape==(len(y),3);risk=y[:,6]+np.maximum(0,-hm)*.25+opp[:,1]*.1;dist=np.column_stack([y[:,6],y[:,7],(h<0).mean(1),(d>0).mean(1),y[:,8],hm,cm,(h[:,:,None]<TH).mean(1),(c[:,:,None]<TH).mean(1),opp])
    else:
        assert opp.shape==(len(y),4);hr=h-mark[:,None];cr=c-mark[:,None];risk=y[:,6]+np.maximum(0,-hm)*.25+y[:,10]+np.abs(cr).mean(1)*.1;dist=np.column_stack([y[:,6],y[:,7],(h<0).mean(1),(d>0).mean(1),y[:,8],hm,cm,(hr[:,:,None]<STH).mean(1),(cr[:,:,None]<STH).mean(1),opp,y[:,10]])
    assert dist.shape[1]==OUT[kind]-2;return g,b.mean(1),risk,dist.astype('f4')

def leaf_tables(dist,w,train_leaf,eval_leaf):
    """Original leaf shrinkage, deferred until trained partition leaves exist."""
    mu=np.average(dist,axis=0,weights=w);out={}
    for j in range(train_leaf.shape[1]):
        ix=train_leaf[:,j].astype('i4');ie=eval_leaf[:,j].astype('i4');n=max(ix.max(),ie.max())+1;count=np.bincount(ix,weights=w,minlength=n);out[str(j)]=np.column_stack([(np.bincount(ix,weights=w*dist[:,z],minlength=n)+20*mu[z])/(count+20) for z in range(dist.shape[1])]).astype('f4')
    return out

def bind(kind,X,typ,ids,y,mark,opp,provenance,valid):
    if not valid.any():return {}
    g,b,risk,dist=label_contract(kind,y,mark,opp);out={};groups=group(kind,typ)
    for r in np.unique(groups[valid]):
        for side in (0,1):
            tr=valid&(groups==r)&(X[:,16]==side)
            if not tr.any():continue
            w=group_weights(ids[tr]);Z=np.ascontiguousarray(X[tr,:WIDTH[kind]],'f4');rounds=24 if kind in ('state','geometry') else 30 if kind=='budget' else 36;part_rounds=16 if kind=='shock' else 12;obj='binary' if kind in ('state','geometry') else 'regression'
            calls=[DeferredCall.bind(LGB_FIT,Z,t[tr],w,'regression',rounds,prior_role=provenance) for t in (g,b)];calls.append(DeferredCall.bind(LGB_FIT,Z,risk[tr],w,obj,part_rounds,prior_role=provenance));out[int(r),side]=dict(calls=calls,dist=dist[tr],weights=w,leaf_tables=leaf_tables,provenance=provenance)
    return out

def native_labels(q,p,j,typ,strict):
    """Mature comparator labels, not independent V3 policy exits. Actual
    known only where its already validated same-event contract is available."""
    r=p['record'];f=int(r['fill']);ex=int(r['exit']);b=int(r['book']);s=int(r['side']);n=len(j);y=np.zeros((n,11),'f4');known=np.zeros(n,bool);sign=-1 if b==2 else 1
    if not p['valid']:return y,known
    end=ex+1 if b==0 else int(r['ready'])+1
    source={int(k):i for i,k in enumerate(p['j'])}
    for i,a in enumerate(j):
        if a>=ex:continue
        if b==0:
            k=source.get(int(a));
            if k is None or not p['known'][k].all():continue
            c=p['objective_close'][k];h=p['objective_hold'][k]
        else:
            ix=np.maximum(a+1,np.searchsorted(q['t'][:end],q['t'][a]+np.array(LAT),'left'))
            if (ix>=end).any():continue
            if strict and ((q['t'][ix]-q['t'][f]>=30000).any() or (q['t'][ix]-q['t'][a]>2000).any()):continue
            if (np.diff(q['t'][a:max(ix)+1])>2000).any():continue
            c=sign*cash(q,f,ix,s)*.01;h=np.repeat(sign*float(r['cash'])*.01,3)
        v=sign*float(cash(q,f,a,s));path=sign*cash(q,f,np.arange(a+1,ex+1),s);recover=(path>=max(0,v)).any();barrier=(path<=v-50).any();y[i,:3]=c;y[i,3:6]=h;y[i,6]=barrier and not recover;y[i,7]=recover;y[i,8]=(v-min(v,path.min()))*.01;y[i,9]=h[0]<0;y[i,10]=0;known[i]=True
    return y,known

class InitialReceiver:
    def __init__(self,seq):self.seq=seq;self.q=seq.q;self.bank=FrozenInitial(seq.month);self.cache={};self.lanes={}
    def packet(self,p):
        r=p['record'];key=tuple(r['identity']);q=self.q
        if key in self.cache:return self.cache[key]
        end=int(r['exit'])+1 if r['book']==0 and p['valid'] else int(r['fill'])+1 if r['book']==0 else int(r['ready'])+1
        a=scan(q[:end],[r['fill']],[r['side']],self.seq.schedule[self.seq.schedule<end]);a['y'],a['known']=native_labels(q,p,a['j'],a['typ'],True)
        z=dict(j=p['j'],typ=p['typ'],X=p['base']);z['y'],z['known']=native_labels(q,p,z['j'],z['typ'],False);out=dict(record=r,first=a,shock=z,forecast={})
        for kind in WIDTH:
            v=z if kind=='shock' else a;out['forecast'][kind]=self.bank.predict(kind,v['X'],v['typ'],np.full(len(v['j']),r['side'],'i1'))
        self.cache[key]=out;return out
    def connect(self):
        counts=Counter();books={}
        for key,lane in self.seq.lanes.items():
            ps=[self.packet(p) for p in lane['paths']];self.lanes[key]=ps;b=lane['teacher'][0];t=Counter(paths=len(ps),first_events=sum(len(p['first']['j']) for p in ps),shock_events=sum(len(p['shock']['j']) for p in ps),first_known=sum(int(p['first']['known'].sum()) for p in ps),shock_known=sum(int(p['shock']['known'].sum()) for p in ps));t.update({kind+'_forecasts':sum(len(p['forecast'][kind]) for p in ps if p['forecast'][kind] is not None) for kind in WIDTH});counts.update(t);books.setdefault(b,Counter()).update(t)
        return dict(counts,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},fit_called=False,authority_changed=False)
    def fit_arguments(self,key,kind,cutoff,*,opportunity_value=None):
        ps={tuple(p['record']['identity']):p for p in self.lanes[key] if self.q['t'][p['record']['ready']]<cutoff};ps=list(ps.values());k='shock' if kind=='shock' else 'first';ps=[p for p in ps if len(p[k]['j'])]
        if not ps:return {}
        X=np.concatenate([p[k]['X'] for p in ps]);y=np.concatenate([p[k]['y'] for p in ps]);typ=np.concatenate([p[k]['typ'] for p in ps]);j=np.concatenate([p[k]['j'] for p in ps]);valid=np.concatenate([p[k]['known'] for p in ps]);ids=np.repeat(np.arange(len(ps)),[len(p[k]['j']) for p in ps]);opp=None
        if kind in ('budget','shock'):
            opp=arrivals(self.q,self.seq.schedule,j);valid &= (self.q['t'][j]+7000<cutoff)&(self.q['t'][j]+7000<=self.q['t'][-1]);
            if kind=='shock':
                # No inference from sparse native paths into a whole-book 120s value.
                if opportunity_value is None:return {}
                v=np.zeros(len(j),'f4');keys=[(tuple(p['record']['identity']),int(a)) for p in ps for a in p[k]['j']];
                for i,identity in enumerate(keys):
                    if identity not in opportunity_value:valid[i]=False;continue
                    value,maturity=opportunity_value[identity];assert maturity>=self.q['t'][j[i]]+120000 and np.isfinite(value) and value>=0
                    valid[i]&=maturity<cutoff;v[i]=value
                opp=np.column_stack([opp,v])
        sign=-1 if ps[0]['record']['book']==2 else 1;return bind(kind,X,typ,ids,y,sign*X[:,2],opp,'native-mature-comparator-not-v3',valid)
    def fit(self,*a,**k):raise PermissionError('training disabled')

@lru_cache(maxsize=1)
def historical_first(month):
    q=qload(month);v=restore(month);f=v['fill_ordinal'];s=v['correct_side'];a=scan(q,f,s,f);n=len(a['j']);y=np.zeros((n,10),'f4');valid=np.zeros(n,'u1');outs=[np.ascontiguousarray(v[f'hft07_hft09_{l}'],'i8') for l in LAT]
    FIRST.labels(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(a['off']),ptr(a['j']),*[ptr(o) for o in outs],ptr(y),ptr(valid));a.update(y=y,valid=valid.astype(bool),maturity=np.maximum.reduce([o[:,4] for o in outs])[a['ids']],opp=arrivals(q,f,a['j']));return a

def source_arguments(month,kind):
    prev=month-1;q=qload(prev);cut=int(qload(month)['t'][0]);v=restore(prev);f=v['fill_ordinal'];t=q['t'][f]
    if kind=='shock':
        a=historical_source(prev);X=a['X'];y=a['y'];ids=a['ids'];j=a['j'];typ=a['typ'];maturity=a['end'][ids];opp=arrivals(q,f,j);lo=np.searchsorted(f,j,'right');hi=np.searchsorted(t,q['t'][j]+120000,'right');c=v['hft07_hft09_0'][:,5]/100.;pref=np.r_[0.,np.cumsum(c)];opp=np.column_stack([opp,np.maximum(0,pref[hi]-pref[lo])]).astype('f4');valid=a['valid']&(maturity<cut)&(q['t'][j]+120000<cut)&(q['t'][j]+120000<=q['t'][-1]);# ensure all scheduled future outcomes matured
        close=v['hft07_hft09_0'][:,4];late=np.flatnonzero(close>=cut);bad=np.searchsorted(late,lo,'left')<np.searchsorted(late,hi,'left');valid&=~bad
    else:
        a=historical_first(prev);X=a['X'];y=a['y'];ids=a['ids'];j=a['j'];typ=a['typ'];maturity=a['maturity'];opp=a['opp'] if kind=='budget' else None;valid=a['valid']&(maturity<cut)
        if kind=='budget':valid&=(q['t'][j]+7000<cut)&(q['t'][j]+7000<=q['t'][-1])
    bindings=bind(kind,X,typ,ids,y,X[:,2],opp,'original-v3-retrospective-source',valid);return bindings,dict(kind=kind,source_month=prev,original_valid=int(a['valid'].sum()),matured=int(valid.sum()),groups=len(bindings),calls=3*len(bindings),excluded=int(a['valid'].sum()-valid.sum()))
