"""Original LN29 individual-expert and uncovered-opportunity learner inputs.
No fitting. Native journal supplies matured locally complete target neighborhoods;
a full original reference fold requires its explicitly complete population.
Source: LN29/refine.py fit_experts and LN29/novelty_gate.py fit.
"""
import ast
import numpy as np
from ln26_29_connection import R,D,func,model
from ln17_25_connection import LN1725Receiver
from ln27_28_competing_learning import source_reference
DAY=86400000
NAMES=('parent_expert','expanded_expert','alternative_expert')
DEEP_NAMES=('correct','novel','subsequent')
ALL_NAMES=('gate',*DEEP_NAMES,*NAMES,'uncovered_gate')

def source_param():
    p=R/'LN29/research.py'
    node=next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PARAM' for t in n.targets))
    env={};exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),env);return env['PARAM']

def original_helpers():
    cal=func('LN27','fit.py','cal',dict(DAY=DAY));fitmask=func('LN27','fit.py','fitmask',dict(DAY=DAY,cal=cal))
    return (func('LN29','research.py','label'),func('LN27','fit.py','match',jit=True),func('LN29','research.py','fitok',dict(DAY=DAY,fitmask=fitmask)))

def labels_for_experts(capture,refs,side):
    """Return exact source label, nearest reference and exact parent one-to-one match."""
    label,match,_=original_helpers();b=capture['primary'];n=len(b)
    if len(refs) and np.any(refs[:,4]==side):
        h,ids=label(b['f'],refs,side)
    else:h=np.zeros(n,bool);ids=np.full(n,-1,'i8')
    pt,pf,ps=capture['parent_policy'];pm=np.zeros(n,bool);parent_ids=np.full(n,-1,'i8')
    if len(refs) and len(pt):
        _,mp=match(pf,ps,refs);i=np.searchsorted(b['t'],pt);ok=(i<n)&(b['t'][np.minimum(i,n-1)]==pt)
        pm[i[ok]]=mp[ok]>=0;parent_ids[i[ok]]=mp[ok]
    return h,ids,pm,parent_ids

def novelty(capture,refs):
    """Exact original uncovered gate target from novelty_gate.py; no score threshold substituted."""
    label,_,_=original_helpers();b=capture['gate_clock'];old=capture['gate_old'];n=len(b)
    if not len(refs):return np.zeros(n,bool),np.zeros(n,bool),np.full(n,-1,'i8')
    h,j=label(b['fill'],refs);ot=b['fill'][old]
    if len(ot):
        k=np.searchsorted(ot,refs[:,2]-1000);reached=(k<len(ot))&(ot[np.minimum(k,len(ot)-1)]<=refs[:,2]+1000)
    else:reached=np.zeros(len(refs),bool)
    return h&~reached[j],h,j

def parent_match_completeness(journal, book, pt, pf, ps):
    """A one-to-one match can propagate along a same-side proposal chain.
    Only certify complete matching components, including all possible +/-1s
    edges; a missing native anchor anywhere in the component censors it.
    The original matching function is unchanged.
    """
    known=np.zeros(len(pf),bool);ready=np.full(len(pf),-1,'i8')
    for side in (1,-1):
        ix=np.flatnonzero(ps==side)
        if not len(ix):continue
        f=pf[ix];cuts=np.r_[0,np.flatnonzero(np.diff(f)>2000)+1,len(ix)]
        for a,b in zip(cuts[:-1],cuts[1:]):
            j=ix[a:b];_,_,k,r=journal.labels(book,pt[j],pf[j])
            if k.all():known[j]=True;ready[j]=r.max()
    return known,ready

def baseline_union(capture,refs,journal=None,book=None):
    """Original five-policy one-to-one union, with native completeness mask.
    Unknown matching components cannot teach a false uncovered target.
    """
    _,match,_=original_helpers();hit=np.zeros(len(refs),bool);known=np.ones(len(refs),bool);ready=refs[:,5].copy() if len(refs) else np.empty(0,'i8')
    for pt,pf,ps in capture['baseline_policies']:
        if not len(refs) or not len(pf):continue
        h,_=match(pf,ps,refs);hit|=h
        if journal is None:continue
        pk,pr=parent_match_completeness(journal,book,pt,pf,ps)
        for side in (1,-1):
            k=np.flatnonzero(refs[:,4]==side);j=np.flatnonzero(ps==side);ft=pf[j]
            if not len(j):continue
            lo=np.searchsorted(ft,refs[k,2]-1000,'left');hi=np.searchsorted(ft,refs[k,2]+1000,'right');bad=np.r_[0,np.cumsum(~pk[j])]
            known[k]&=bad[hi]==bad[lo]
            for z,a,b in zip(k,lo,hi):
                if b>a:ready[z]=max(ready[z],int(pr[j[a:b]].max()))
    return hit,known,ready

def original_role_fold(capture,refs,leg,month,rng_gate,rng_deep,*,cutoff_ms):
    """Exact original gate/deep source-reference samplers, no fit.
    Genuine original leg metadata required; native leg identities not fabricated.
    """
    refs=np.asarray(refs,'i8');leg=np.asarray(leg,'i4');assert len(refs)==len(leg) and len(refs)>0 and np.all(refs[:,5]<cutoff_ms)
    label,_,fitok=original_helpers();g=capture['gate_clock'];b=capture['primary'];hit,j=label(g['fill'],refs);pr=np.where(hit,.14,.007);z=fitok(g['t'],g['fill'])&((g['mask']&3)>0)&(rng_gate.random(len(g))<pr)
    out={'gate':dict(X=capture['gate_features'][z],y=hit[z].astype('i1'),weight=(1/pr[z]).astype('f4'),params=dict(source_param(),num_leaves=15,max_depth=4),num_boost_round=24,fit_allowed=False)}
    if month not in range(5,10):return out
    union,_,_=baseline_union(capture,refs);eligible=fitok(b['t'],b['f']);X=[];Y={n:[] for n in DEEP_NAMES};W=[]
    for si,side in enumerate((1,-1)):
        h,j=label(b['f'],refs,side);flag=b['flags'][:,0]==side;pr=np.where(flag,.8,np.where(h,.5,.06));z=eligible&(rng_deep.random(len(b))<pr)
        X.append(capture['deep_features'][si][z]);W.append((1/pr[z]).astype('f4'))
        for n,v in zip(DEEP_NAMES,(h,h&~union[j],h&(leg[j]>1))):Y[n].append(v[z].astype('i1'))
    x=np.concatenate(X);w=np.concatenate(W)
    for n,r in zip(DEEP_NAMES,(40,24,24)):out[n]=dict(X=x,y=np.concatenate(Y[n]),weight=w,params=dict(source_param(),seed=2902),num_boost_round=r,fit_allowed=False)
    return out

class LN29ExpertReceiver:
    def __init__(self,parent,journal=None):
        self.parent=parent;self.capture=parent.ln29_learning_inputs;self.books={};self.routes={};self.journal=journal
        if journal is not None and not np.array_equal(journal.q,parent.q):raise ValueError('LN29 journal quote domain mismatch')
    def connect(self):
        b=self.capture['primary'];f=self.parent.front;src=LN1725Receiver(f);gate=self.capture['gate_clock'];counts={}
        for book in range(3):
            refs=src.references(book) if self.journal is None else self.journal.references(book);pack={}
            if self.journal is not None:
                _,_,known_base,ready_base=self.journal.labels(book,b['t'],b['f'])
                _,_,known_gate,ready_gate=self.journal.labels(book,gate['t'],gate['fill'])
                pt,pf,ps=self.capture['parent_policy'];pk,pr=parent_match_completeness(self.journal,book,pt,pf,ps)
                pi=np.searchsorted(b['t'],pt);good=(pi<len(b))&(b['t'][np.minimum(pi,len(b)-1)]==pt)
                parent_known=np.zeros(len(b),bool);parent_ready=np.full(len(b),-1,'i8');parent_known[pi[good]]=pk[good];parent_ready[pi[good]]=pr[good]
            for side in (1,-1):
                si=int(side<0);h,ids,pm,pid=labels_for_experts(self.capture,refs,side)
                for k,name in enumerate(NAMES):
                    ix,x=self.capture['expert_features'][(name,side)];y=(pm if k==0 else h)[ix];rid=(pid if k==0 else ids)[ix]
                    known=y.copy();ready=np.full(len(ix),-1,'i8');cash=np.zeros(len(ix),'i8');cash_known=np.zeros(len(ix),bool)
                    if self.journal is not None:
                        known=(parent_known[ix] if k==0 else known_base[ix,si]).copy()
                        ready=(parent_ready[ix] if k==0 else ready_base[ix,si]).copy()
                    if len(refs):
                        rr=refs[np.maximum(rid,0)];valid=(rid>=0)&(rr[:,4]==side)&(b['t'][ix]<rr[:,3])&(b['f'][ix]<=rr[:,3]);known&=~y|valid
                        cash_known=known&y&valid;ready[cash_known]=np.maximum(ready[cash_known],rr[cash_known,5]);cash[cash_known]=rr[cash_known,6]
                    elif self.journal is None:known[:]=False
                    known&=ready>=0;known&=ready<int(self.parent.q['t'][-1]);cash_known&=known
                    pack[(name,side)]={'features':x,'candidate_indices':ix,'decision_ms':b['t'][ix],'fill_ms':b['f'][ix],'known':known,'label':np.where(known,y,-1).astype('i1'),'maturity_ms':np.where(known,ready,-1),'signed_cash':cash,'cash_known':cash_known,'objective_cash':cash*(-1 if book==2 else 1)}
            nov,hit,j=novelty(self.capture,refs);known=hit.copy();ready=np.full(len(gate),-1,'i8')
            if self.journal is not None:known=known_gate.all(1);ready=ready_gate.max(1)
            if len(refs):
                rr=refs[np.maximum(j,0)];valid=(gate['t']<rr[:,3])&(gate['fill']<=rr[:,3])&(rr[:,2]+1000<=self.parent.q['t'][-1]);known&=~hit|valid
                pos=known&hit;ready[pos]=np.maximum(ready[pos],np.maximum(rr[pos,5],rr[pos,2]+1000))
            elif self.journal is None:known[:]=False
            known&=(ready>=0)&(ready<int(self.parent.q['t'][-1]))
            for side in (1,-1):
                kk=known.copy()
                if len(refs):kk&=~hit|(refs[np.maximum(j,0),4]==side)
                pack[('uncovered_gate',side)]={'features':self.capture['gate_features'],'decision_ms':gate['t'],'fill_ms':gate['fill'],'known':kk,'label':np.where(kk,nov.astype('i1'),-1),'maturity_ms':np.where(kk,ready,-1)}
            # Original direct gate and three deep heads. The underlying
            # features and target arithmetic are source-identical. Actual role
            # positives require the original leg, not a guessed basket counter.
            hit,j=(original_helpers()[0](gate['fill'],refs) if len(refs) else (np.zeros(len(gate),bool),np.full(len(gate),-1,'i8')))
            gk=hit.copy() if self.journal is None else known_gate.all(1).copy();gr=np.full(len(gate),-1,'i8') if self.journal is None else ready_gate.max(1).copy()
            if len(refs):
                rr=refs[np.maximum(j,0)];gk&=~hit|((gate['t']<rr[:,3])&(gate['fill']<=rr[:,3]));k=gk&hit;gr[k]=np.maximum(gr[k],rr[k,5])
            gk&=(gr>=0)&(gr<int(self.parent.q['t'][-1]));union,uk,ur=baseline_union(self.capture,refs,self.journal,book)
            for si,side in enumerate((1,-1)):
                kk=gk.copy()
                if len(refs):kk&=~hit|(refs[np.maximum(j,0),4]==side)
                pack['gate',side]=dict(features=self.capture['gate_features'],decision_ms=gate['t'],fill_ms=gate['fill'],known=kk,label=np.where(kk,hit,-1).astype('i1'),maturity_ms=np.where(kk,gr,-1))
                h,ids,_,_=labels_for_experts(self.capture,refs,side);x=self.capture['deep_features'][si];k=h.copy() if self.journal is None else known_base[:,si].copy();rd=np.full(len(b),-1,'i8') if self.journal is None else ready_base[:,si].copy()
                n=np.zeros(len(b),bool);nk=k.copy();nr=rd.copy()
                if len(refs):
                    rr=refs[np.maximum(ids,0)];k&=~h|((ids>=0)&(b['t']<rr[:,3])&(b['f']<=rr[:,3]));v=k&h;rd[v]=np.maximum(rd[v],rr[v,5]);n=h&~union[np.maximum(ids,0)];nk=k&(~h|uk[np.maximum(ids,0)]);nr=rd.copy();v=nk&h;nr[v]=np.maximum(nr[v],ur[np.maximum(ids[v],0)])
                k&=(rd>=0)&(rd<int(self.parent.q['t'][-1]));nk&=(nr>=0)&(nr<int(self.parent.q['t'][-1]));rk=k&~h
                for name,val,valid,mat in [('correct',h,k,rd),('novel',n,nk,nr),('subsequent',np.zeros(len(b),bool),rk,rd)]:
                    pack[name,side]=dict(features=x,decision_ms=b['t'],fill_ms=b['f'],known=valid,label=np.where(valid,val,-1).astype('i1'),maturity_ms=np.where(valid,mat,-1))
            self.books[book]=pack;counts[str(book)]={f'{k[0]}:{k[1]}':{'observed':len(v['features']),'known':int(v['known'].sum()),'positive':int((v['label']==1).sum()),'negative':int((v['label']==0).sum())} for k,v in pack.items()}
        for key,lane in self.parent.lanes.items():self.routes[key]=lane['source']
        return {'book_observations':counts,'recipient_origins':len(self.routes),'recipient_lanes':len({k[0] for k in self.routes}),'expert_width':model(D('LN29')/'parent_expert.lgb').num_feature(),'deferred_recipient_interfaces':len(ALL_NAMES)*len(self.routes),'original_heads':ALL_NAMES,'native_role_positive_available':False,'fit_called':False,'native_negative_population_complete':False,'direct_journal_connected':self.journal is not None,'authority_changed':False}
    def read(self,key,name,cutoff_ms):
        book,side=self.routes[key];p=self.books[book][name,1 if side==0 else -1];ix=p['known']&(p['maturity_ms']<cutoff_ms)
        return {**{k:v[ix] for k,v in p.items()},'fit_ready':False,'source_population':'mature native admission-journal neighborhoods' if self.journal is not None else 'observed native subset'}
    def prepare_native_fold(self,book,month,rng_experts,rng_novelty,*,cutoff_ms,rng_gate,rng_deep):
        """Original LN29 fit masks, sampling and weights; deferred, never fit.
        This is a native admitted-origin target domain, not the original merged
        reference population. Unknown/censored neighborhoods stay excluded.
        Source sampling RNG streams are supplied by the caller across months.
        """
        if self.journal is None:raise ValueError('direct native journal required')
        if month!=self.parent.front.month:raise ValueError('LN29 month domain mismatch')
        label,_,fitok=original_helpers();b=self.capture['primary'];g=self.capture['gate_clock'];refs=self.journal.references(book);eligible=fitok(b['t'],b['f']);out={}
        hit,_=label(g['fill'],refs) if len(refs) else (np.zeros(len(g),bool),None);pr=np.where(hit,.14,.007);z=fitok(g['t'],g['fill'])&((g['mask']&3)>0)&(rng_gate.random(len(g))<pr)
        for side in (1,-1):
            p=self.books[book]['gate',side];k=z&p['known']&(p['maturity_ms']<cutoff_ms);out['gate',side]=dict(X=p['features'][k],y=p['label'][k],weight=(1/pr[k]).astype('f4'),maturity_ms=p['maturity_ms'][k],params=dict(source_param(),num_leaves=15,max_depth=4),num_boost_round=24,fit_allowed=False,book=book,complete_native_fold=False)
        if month not in range(5,10):return out
        for side in (1,-1):
            h,_,_,_=labels_for_experts(self.capture,refs,side);flag=b['flags'][:,0]==side;pr=np.where(flag,.8,np.where(h,.5,.06));z=eligible&(rng_deep.random(len(b))<pr)
            for name,rounds in zip(DEEP_NAMES,(40,24,24)):
                p=self.books[book][name,side];k=z&p['known']&(p['maturity_ms']<cutoff_ms);out[name,side]=dict(X=p['features'][k],y=p['label'][k],weight=(1/pr[k]).astype('f4'),maturity_ms=p['maturity_ms'][k],params=dict(source_param(),seed=2902),num_boost_round=rounds,fit_allowed=False,book=book,complete_native_fold=False,requires_original_positive_leg_identity=name=='subsequent')

        for side in (1,-1):
            h,ids,pm,_=labels_for_experts(self.capture,refs,side)
            cnt=np.bincount(ids[h],minlength=max(1,len(refs)))
            for k,name in enumerate(NAMES):
                p=self.books[book][name,side];ix=p['candidate_indices'];pr=np.ones(len(b)) if k==0 else np.where(h,.8,.12 if k==1 else .18)
                w=np.ones(len(b)) if k==0 else np.where(h,1/np.sqrt(np.maximum(1,cnt[np.maximum(ids,0)])),1.)
                sample=eligible&(rng_experts.random(len(b))<pr);z=sample[ix]&p['known']&(p['maturity_ms']<cutoff_ms)
                out[name,side]=dict(X=p['features'][z],y=p['label'][z],weight=(w[ix][z]/pr[ix][z]).astype('f4'),maturity_ms=p['maturity_ms'][z],params=dict(source_param(),num_leaves=47,max_depth=7,min_data_in_leaf=100,seed=2904,learning_rate=.075),num_boost_round=64 if k==0 else 72,fit_allowed=False,book=book,complete_native_fold=False)
        nov,hit,j=novelty(self.capture,refs);pr=np.where(nov,.55,np.where(hit,.05,.008));z=fitok(g['t'],g['fill'])&((g['mask']&3)>0)&~self.capture['gate_old']&(rng_novelty.random(len(g))<pr);counts=np.bincount(j[nov],minlength=max(1,len(refs)));w=np.where(nov,1/np.sqrt(np.maximum(1,counts[np.maximum(j,0)])),1.)
        for side in (1,-1):
            p=self.books[book]['uncovered_gate',side];k=z&p['known']&(p['maturity_ms']<cutoff_ms);out['uncovered_gate',side]=dict(X=p['features'][k],y=p['label'][k],weight=(w[k]/pr[k]).astype('f4'),maturity_ms=p['maturity_ms'][k],params=dict(source_param(),num_leaves=23,max_depth=5,seed=2905),num_boost_round=36,fit_allowed=False,book=book,complete_native_fold=False)
        return out
    def prepare_source_fold(self,archive,month,*,cutoff_ms,rng_gate,rng_deep,rng_experts,rng_novelty):
        """Pinned full original reference labels, separate from any native book.
        The source may be complete while the captured candidate prefix is not.
        """
        if month!=self.parent.front.month:raise ValueError('LN29 source fold month domain mismatch')
        a,leg,h=source_reference(archive,month);refs=np.column_stack([a,a[:,3]])
        result=original_role_fold(self.capture,refs,leg,month,rng_gate,rng_deep,cutoff_ms=cutoff_ms)
        if month in range(5,10):result.update(self.prepare_original_fold(refs,month,rng_experts,rng_novelty,population_complete=True,cutoff_ms=cutoff_ms))
        return {k:dict(v,fit_allowed=False,reference_only=True,source_archive_sha256=h,complete_candidate_fold=False) for k,v in result.items()}
    def prepare_original_fold(self,refs,month,rng_experts,rng_novelty,*,population_complete,cutoff_ms):
        """Prepare exact original sampling and weight contracts, no training.
        Caller must provide the complete independent reference universe, sorted
        original IDs and readiness column. RNGs are advanced in the original
        month/side/expert order across months, not independently reseeded.
        """
        if not population_complete:raise ValueError('original negative population is not established')
        refs=np.asarray(refs,dtype='i8');assert refs.ndim==2 and refs.shape[1]>=6 and len(refs) and np.all(np.diff(refs[:,2])>=0) and np.all(refs[:,5]<cutoff_ms)
        if month not in range(5,10):raise ValueError('LN29 expert/uncovered original source months are May–September')
        label,_,fitok=original_helpers();b=self.capture['primary'];g=self.capture['gate_clock'];eligible=fitok(b['t'],b['f']);result={}
        for side in (1,-1):
            h,ids,pm,_=labels_for_experts(self.capture,refs,side);cnt=np.bincount(ids[h],minlength=len(refs));
            for k,name in enumerate(NAMES):
                ix,x=self.capture['expert_features'][(name,side)];y=pm if k==0 else h;pr=np.ones(len(b)) if k==0 else np.where(h,.8,.12 if k==1 else .18);w=np.ones(len(b)) if k==0 else np.where(h,1/np.sqrt(np.maximum(1,cnt[np.maximum(ids,0)])),1.);sample=eligible&(rng_experts.random(len(b))<pr);z=sample[ix];result[(name,side)]={'X':x[z],'y':y[ix][z],'weight':(w[ix][z]/pr[ix][z]).astype('f4'),'params':dict(source_param(),num_leaves=47,max_depth=7,min_data_in_leaf=100,seed=2904,learning_rate=.075),'num_boost_round':64 if k==0 else 72}
        nov,hit,j=novelty(self.capture,refs);pr=np.where(nov,.55,np.where(hit,.05,.008));z=fitok(g['t'],g['fill'])&((g['mask']&3)>0)&~self.capture['gate_old']&(rng_novelty.random(len(g))<pr);counts=np.bincount(j[nov],minlength=len(refs));w=np.where(nov,1/np.sqrt(np.maximum(1,counts[j])),1.);result['uncovered_gate']={'X':self.capture['gate_features'][z],'y':nov[z],'weight':(w[z]/pr[z]).astype('f4'),'params':dict(source_param(),num_leaves=23,max_depth=5,seed=2905),'num_boost_round':36}
        return result
