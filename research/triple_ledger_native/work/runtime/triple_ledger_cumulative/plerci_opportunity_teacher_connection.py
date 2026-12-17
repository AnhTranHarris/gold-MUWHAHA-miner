"""Deferred PLERCI03/11/12 teachers. No fitting or execution authority.
Native admitted-anchor path comparators and original V3 source schedule are distinct.
"""
from collections import Counter
from functools import lru_cache,partial
from types import SimpleNamespace
import ast,hashlib
import numpy as np
import pandas as pd
from plerci01_03_connection import InitialReceiver,native_labels
from plerci_recovery_connection import W,R,restore,qload
from plerci_sequence_connection import cash,gaps,weights,LGB_FIT,SequenceReceiver,ptr
from plerci_capital_connection import cadence,CapitalBank,K,OP,wait_labels
from hft02_03_connection import DeferredCall

class MatureOpportunity:
    """Original 120s sum on a declared complete admitted-anchor universe.
    Each book/side has its own signed cash and objective. Missing paths censor
    the whole window. The native adaptation is not the original V3 population.
    """
    def __init__(self,q,f,s,out,records,*,complete_journal):
        if not complete_journal:raise ValueError('complete account journal required')
        self.q=q;f=np.asarray(f);s=np.asarray(s);out=np.asarray(out);self.f=f;self.s=s;self.out=out
        assert len(f)==len(s)==len(out) and np.all(np.diff(f)>=0) and np.all((f>=0)&(f<len(q)))
        ids=np.flatnonzero(out[:,0]==1);assert np.all((out[:,14]>0)<=(out[:,0]==1));self.admitted=ids;allowed=set(ids);self.rows={};self.exits={}
        for r in records:
            tid,b,d=map(int,r['identity']);key=(tid,b,d)
            if key in self.rows:raise ValueError('duplicate book identity')
            if tid not in allowed or f[tid]!=r['fill'] or (b==0 and s[tid]!=d):raise ValueError('anchor/account mismatch')
            ex,ready=int(r['exit']),int(r['ready'])
            if not int(f[tid])<ex<ready<len(q):continue
            if q['t'][ready]<=q['t'][f[tid]]+32000:continue
            c=int(cash(q,int(f[tid]),ex,d));assert c==int(r['cash'])
            if b==0:
                if not out[tid,14] or int(out[tid,1])!=ex:continue
                assert int(out[tid,5])==c*int(out[tid,16]);assert int(out[tid,4])==int(q['t'][ex])
            self.rows[key]=(c,int(q['t'][ready]));self.exits[key]=int(q['t'][ex])
        self.streams={}
        for b in range(3):
            for d in range(2):
                k=ids[s[ids]==d] if b==0 else ids
                v=[self.rows.get((int(i),b,d)) for i in k];known=np.array([x is not None for x in v],bool);c=np.array([x[0] if x else 0 for x in v],'i8');m=np.array([x[1] if x else np.iinfo('i8').max for x in v],'i8')
                self.streams[b,d]=(f[k],q['t'][f[k]],m,np.r_[0,np.cumsum(c)],np.r_[0,np.cumsum(~known)])
    def query(self,b,d,j,cutoff):
        f,t,m,p,bad=self.streams[b,d];now=int(self.q['t'][j]);end=now+120000
        if end>=cutoff or end>self.q['t'][-1]:return None
        lo=np.searchsorted(f,j,'right');hi=np.searchsorted(t,end,'right')
        if bad[hi]!=bad[lo]:return None
        ready=max(end,int(m[lo:hi].max()) if hi>lo else end)
        if ready>=cutoff:return None
        signed=int(p[hi]-p[lo]);objective=max(0,(-signed if b==2 else signed)/100.)
        return objective,ready,signed,int(hi-lo)
    def attach(self,initial,cutoff):
        out={};counts=Counter()
        for key,paths in initial.lanes.items():
            for p in paths:
                r=p['record'];ident=tuple(r['identity'])
                for j in p['shock']['j']:
                    k=(ident,int(j));ans=self.query(r['book'],r['side'],int(j),cutoff)
                    if ans is not None:
                        out[k]=ans[:2];counts['known_routed_events']+=1;counts['book_'+str(r['book'])]+=1
                    else:counts['censored_routed_events']+=1
        initial.opportunity_value=out;initial.opportunity_population=self
        initial.shock_teacher_arguments=lambda key,cut:initial.fit_arguments(key,'shock',cut,opportunity_value=out)
        by=Counter();n=0;rows=0
        for key in initial.lanes:
            a=initial.shock_teacher_arguments(key,cutoff);n+=sum(len(x['calls']) for x in a.values());rows+=sum(len(x['dist']) for x in a.values())
            if a:by[str(initial.lanes[key][0]['record']['book'])]+=sum(len(x['calls']) for x in a.values())
        return dict(counts,unique_known_events=len(out),eligible_teacher_deliveries=rows,deferred_bindings=n,bindings_by_book=dict(by),admitted_anchors=len(self.admitted),known_book_records=len(self.rows),recipient_origins=len(initial.lanes),fit_called=False,authority_changed=False)

def journal_frontier(q,f,s,out,month,lane_template):
    """Separate full-journal witness, strict 30s extrema; not the old 39-anchor fixture."""
    gap=gaps(q);rows=[];ref={};times=q['t'];n=len(q)
    for i in np.flatnonzero(out[:,0]==1):
        i=int(i);a=int(f[i]);rd=int(np.searchsorted(times,times[a]+32000,'right'))
        if rd>=n:continue
        def add(b,d,e,c,rq=-1,known=False):
            ident=(i,b,d);rows.append(dict(identity=ident,book=b,side=d,fill=a,exit=e,ready=rd,cash=c,reference=rq,reference_known=np.array([known,False,False]),reference_cash=np.array([c,0,0],'i8')));ref[ident]=np.array([e if known else -1,-1,-1],'i8')
        d=int(s[i]);e=int(out[i,1]);ok=bool(out[i,14] and a<e<rd and gap[e]==gap[a])
        if ok:
            c=int(cash(q,a,e,d));assert c*int(out[i,16])==int(out[i,5]);rq=int(out[i,2])-a if out[i,2]>=0 else -(int(out[i,3])-int(times[a])+1);add(0,d,e,c,rq,True)
        else:add(0,d,-1,0)
        h=int(np.searchsorted(times,times[a]+30000,'right'));valid=h<n and h>a+2 and gap[h]==gap[a]
        for b in (1,2):
            for d in (0,1):
                if not valid:add(b,d,-1,0);continue
                j=np.arange(a+2,h);v=cash(q,a,j,d);k=int(np.argmax(v) if b==1 else np.argmin(v));add(b,d,int(j[k]),int(v[k]))
    lanes=[]
    for l in lane_template:
        bs=tuple(l['teacher']);lanes.append(dict(key=l['key'],teacher=list(bs),paths=[i for i,r in enumerate(rows) if (r['book'],r['side'])==bs]))
    return SimpleNamespace(q=q,month=month,records=rows,lane_map=lanes),ref

@lru_cache(maxsize=3)
def source_entry(month):
    """Exact original V3 plus residual receipt, not newly generated outcomes."""
    q=qload(month);v=restore(month);f=v['fill_ordinal'];s=v['correct_side'];t=np.ascontiguousarray(q['t'][f],'i8');X=cadence(q,np.maximum(f-1,0),s);cost=np.ascontiguousarray((np.where(s,q['b'][f],q['a'][f])/50.+q['a'][f]-q['b'][f]+2)/100.,'f8')
    index=pd.read_csv(R/'receipt_index.csv').set_index('scenario');ys=[];ends=[];ok=[];signed=[];gap=[]
    for lat in (0,250,1000):
        a=np.column_stack([v[f'hft07_hft09_{lat}'],np.zeros(len(f),'i8')])
        if month>1:
            row=index.loc[f'diff_{month:02}_residual_{lat}.npz'];p=R/row.archive_path;assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==row.sha256
            with np.load(p,allow_pickle=False) as z:a[z['i']]=z['o']
        # Original native labels admit incomplete parent rows and mask them; do
        # not use stricter public wrapper that rejects their sentinel times.
        end=np.ascontiguousarray(a[:,4],'i8');net=np.ascontiguousarray(a[:,5]/100.,'f8');y=np.empty((len(f),4,4),'f4');k=np.empty(len(f),'u1')
        OP.opportunity(*map(ptr,(t,end,cost,net,end)),len(f),int(q['t'][-1]),ptr(y),ptr(k));k=k.astype(bool)&a[:,14].astype(bool);ys.append(y);ok.append(k);ends.append(end);signed.append(net);gap.append(a[:,6])
    end=np.maximum.reduce(ends);valid=(np.minimum.reduce(ends)>0)&(f>0)
    return dict(X=X,t=t,cost=cost,end=end,valid=valid,Y=np.mean(ys,axis=0),known=np.logical_and.reduce(ok),signed=np.column_stack(signed).astype('f4'),gap=np.maximum.reduce(gap),coverage=int(q['t'][-1]))

def source_bindings(month,kind):
    prev=month-1;z=source_entry(prev);cut=int(qload(month)['t'][0]);X=z['X'];v=z['valid']&(z['end']<cut)
    if kind=='opportunity':y=z['Y'][:,:,0];v&=z['known']
    elif kind=='wait':
        if prev<2:raise ValueError('original forward opportunity bank unavailable')
        bank=CapitalBank(prev);p=bank.infer('opportunity',X);g=bank.infer('entry',X)
        if p is None or g is None:raise ValueError('original prior-month frozen opportunity/gap bank unavailable')
        y,v0=wait_labels(z['t'],z['cost'],np.column_stack([p,g[:,-1]]),z['coverage'],prior_oof=True);v=v0&(z['t']+120000<cut)
    else:raise ValueError(kind)
    w=weights(np.flatnonzero(v));calls={i:DeferredCall.bind(partial(LGB_FIT,rounds=20),X[v],y[v,i],w,prior_role='original-V3-chronological-source-'+kind) for i in range(4)}
    return calls,dict(kind=kind,source_month=prev,forward_month=month,population=len(X),eligible=int(v.sum()),bindings=len(calls),fit_called=False,scope='historical source only; not independent native book prior')

from dataclasses import dataclass
@dataclass(frozen=True)
class PriorOpportunityForecast:
    recipient:tuple
    identity:tuple
    fitted_before_ms:int
    decision_ms:int
    values:tuple
    provenance:str

class AffordableTeacher:
    """Original first-affordable-child and discounted wait mechanics. Native
    path adaptation uses original 50x reference cost and signed cash for
    affordability in every book. Loss orientation acts on the utility target
    only: never turn destructive cash into account buying power.
    """
    def __init__(self,pop,lanes,month):
        self.pop=pop;self.lanes=lanes;self.month=month;self.cache={};self.wait_contracts={};self.stream_cache={}
        for key,paths in lanes.items():
            if isinstance(paths,dict):paths=paths['paths']
            ids={tuple((p['p'] if 'p' in p else p)['record']['identity']) for p in paths}
            if not ids:continue
            bs={i[1:] for i in ids};assert len(bs)==1
            self.cache[key]=(next(iter(bs)),ids)
    def stream(self,bs,cut):
        ck=(bs,cut)
        if ck in self.stream_cache:return self.stream_cache[ck]
        b,d=bs;p=self.pop;q=p.q;ids=p.admitted[p.s[p.admitted]==d] if b==0 else p.admitted
        # Require actual observed entry and its decision quote; no anchor zero.
        ids=ids[p.f[ids]>0];f=p.f[ids];t=np.ascontiguousarray(q['t'][f],'i8');X=cadence(q,f-1,np.full(len(f),d,'i1'));cost=np.ascontiguousarray((np.where(d,q['b'][f],q['a'][f])/50.+q['a'][f]-q['b'][f]+2)/100.,'f8')
        ident=[(int(i),b,d) for i in ids];known=np.array([i in p.rows and p.rows[i][1]<cut for i in ident],bool);m=np.array([p.rows[i][1] if k else np.iinfo('i8').max for i,k in zip(ident,known)],'i8');close=np.array([p.exits[i] if k else int(t[j]) for j,(i,k) in enumerate(zip(ident,known))],'i8');net=np.array([p.rows[i][0]/100. if k else 0. for i,k in zip(ident,known)],'f8');self.stream_cache[ck]=(ident,f,t,X,cost,known,m,close,net);return self.stream_cache[ck]
    def opportunity(self,key,cut):
        bs,allowed=self.cache[key];ident,f,t,X,cost,known,m,close,net=self.stream(bs,cut);n=len(f);coverage=min(int(self.pop.q['t'][-1]),cut-1);Y=np.empty((n,4,4),'f4');ok=np.empty(n,'u1');OP.opportunity(*map(ptr,(t,close,cost,net,m)),n,coverage,ptr(Y),ptr(ok));v=ok.astype(bool)&known&np.array([i in allowed for i in ident],bool);v&=(close+120000<cut)
        # Unknown selected children have maturity sentinel > coverage and are
        # rejected by original kernel; preserve original starvation/access labels.
        Yobj=Y[:,:,0]*(-1 if bs[0]==2 else 1);w=weights(np.flatnonzero(v));calls={i:DeferredCall.bind(partial(LGB_FIT,rounds=20),X[v],Yobj[v,i],w,prior_role='native-admitted-anchor-signed-affordability-comparator') for i in range(4)} if v.any() else {}
        return dict(calls=calls,known=v,signed_labels=Y,objective_utility=Yobj,identities=ident,source_cost_leverage=50,scope='path comparator only, not independent account balance')
    def wait(self,key,cut,prior):
        if prior is None:return {} # cannot fabricate prior-book OOF predictions
        bs,allowed=self.cache[key];ident,f,t,X,cost,known,m,close,net=self.stream(bs,cut);p=self.pop;pred=[]
        for id,j in zip(ident,f):
            z=prior.get(id)
            if not isinstance(z,PriorOpportunityForecast) or z.recipient!=key or z.identity!=id or z.provenance!='independent-book-out-of-time' or z.decision_ms!=int(p.q['t'][j-1]) or not z.fitted_before_ms<z.decision_ms:raise ValueError('complete genuine earlier-book forecast stream required')
            if len(z.values)!=5 or not np.isfinite(z.values).all():raise ValueError('prior forecast width')
            pred.append(z.values)
        y,v=wait_labels(t,cost,np.asarray(pred,'f4'),min(int(p.q['t'][-1]),cut-1),prior_oof=True);v&=np.array([i in allowed for i in ident],bool)&(t+120000<cut);w=weights(np.flatnonzero(v));return {i:DeferredCall.bind(partial(LGB_FIT,rounds=20),X[v],y[v,i],w,prior_role='independent-book-out-of-time-wait') for i in range(4)} if v.any() else {}
    def connect(self,cut):
        counts=Counter();by=Counter()
        for key in self.cache:
            z=self.opportunity(key,cut);n=int(z['known'].sum());counts['routed_known']+=n;counts['bindings']+=len(z['calls']);by[self.cache[key][0][0]]+=n;assert not self.wait(key,cut,None)
        return dict(counts,by_book=dict(by),recipient_origins=len(self.cache),wait_interfaces=len(self.cache),independent_wait_prior_missing=True,fit_called=False,authority_changed=False)

def native_book_records(q,f,s,out,dual,loss):
    """Use genuine native ledger reads, not recomputed policy-reference extrema.
    The two 23-column arrays are dl41_read / ml_read in signed cents.
    All rows match the actual journal's exact fill/side and 32s maturity.
    """
    assert dual.shape==loss.shape and dual.shape[1]==23 and np.array_equal(dual[:,:13],loss[:,:13]);g=gaps(q);times=np.ascontiguousarray(q['t']);by={(int(f[i]),int(s[i])):int(i) for i in np.flatnonzero(out[:,0]==1)};rows=[]
    if len(by)!=int((out[:,0]==1).sum()):raise ValueError('ambiguous native fill identity')
    for a,l in zip(dual,loss):
        fill,d=int(a[0]),int(a[2]);tid=by[(fill,d)];ready=int(np.searchsorted(times,times[fill]+32000,'right'))
        if ready>=len(q):continue
        e=int(a[6]);known=bool(out[tid,14] and fill<e<ready and g[e]==g[fill]);
        if known:
            assert e==int(out[tid,1]) and int(a[8])==int(cash(q,fill,e,d)) and int(a[9])==int(out[tid,5]);rows.append(dict(identity=(tid,0,d),fill=fill,exit=e,ready=ready,cash=int(a[8])))
        for b,z in ((1,a),(2,l)):
            if not z[22] or not fill<int(z[10])<ready:continue
            for d in (0,1):
                e=int(z[19+d]);assert fill+2<=e<int(z[10]) and q['t'][e]<=q['t'][fill]+30000 and g[e]==g[fill];rows.append(dict(identity=(tid,b,d),fill=fill,exit=e,ready=ready,cash=int(z[17+d])))
    return rows
