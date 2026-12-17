"""PLERCI10–12 additive reserve/continuity receiver. Original historical priors
are reference-only. Virtual book cash never enters the actual account chain.
No model fitting, promotion, or order mutation is performed here.
"""
from plerci_sequence_connection import *
from functools import partial
K=np.array([0.,2.,10.,40.],dtype='f4')
UTILITY=original_defs(CD/'fit_capital.py',('utility',),(),dict(np=np))['utility']
OP=native(W/'plerci_opportunity_original.so',{'opportunity':[P]*5+[I,C.c_int64,P,P]})
WT=native(W/'plerci_wait_original.so',{'wait_labels':[P,P,P,I,C.c_int64,P,P]})

class ActualChain:
    """One complete observed account execution journal, including rejected offers.
    The source's settlement tie-break is (exit ordinal, candidate index).
    Queries at an event conservatively consume only strictly earlier closures.
    Day reset applies to offline teacher cohorts, not a continuous live account.
    """
    def __init__(self,q,anchors,out,month,*,complete_journal):
        if not complete_journal:raise ValueError('Full account journal required')
        self.q=q;self.f=np.asarray(anchors);self.out=np.asarray(out);self.month=month
        assert self.out.shape[0]==len(self.f) and self.out.shape[1]>=16 and np.all(np.diff(self.f)>=0)
        u=np.flatnonzero(self.out[:,14]);assert np.all(self.out[u,1]>self.f[u]) and np.all(self.out[u,1]<len(q))
        u=u[np.lexsort((u,self.out[u,1]))];self.u=u;self.exit=self.out[u,1];self.cash=self.out[u,5];self.states=HISTORY(self.cash)
        assert self.states.shape==(len(u)+1,) and np.all((self.states>=0)&(self.states<108))
        path=QD/f'chain_table_{month:02}.npz';self.prior=None
        if path.exists():
            with np.load(path,allow_pickle=False) as z:self.prior={k:np.array(z[k]) for k in ('reserve','prob')}
    def observe(self,j):
        j=np.asarray(j,'i8');assert np.all((j>=0)&(j<len(self.q)))
        count=np.searchsorted(self.exit,j,'left');state=self.states[count];out=dict(count=count,state=state)
        if self.prior is not None:out.update(reserve_reference=self.prior['reserve'][state],probability_reference=self.prior['prob'][state])
        return out
    def teacher(self,frontier_ms,*,daily_reset=False):
        """Raw original next-three label arguments, not fitted table.
        Only complete daily cohorts may be admitted to the original table fit.
        A partial current day is not labelled as starvation or terminal censor.
        """
        if not daily_reset:raise ValueError('Original PLERCI10 training uses independent $100 daily-reset cohorts')
        raise ValueError('Supply full independently reset daily account receipts to daily_teacher')
    @staticmethod
    def daily_teacher(q,anchors,out,*,coverage_ms,complete_day,account_start_cents):
        if not complete_day or account_start_cents!=10000:raise ValueError('Original daily reset / coverage required')
        chain=ActualChain(q,anchors,out,0,complete_journal=True);u=chain.u;u=u[out[u,4]<coverage_ms];c=out[u,5];N=len(c);k=max(0,N-2);lab=np.full(N+1,27,'i4');dd=np.full(N+1,np.nan,'f4');starve=np.zeros(N+1,'u1')
        if k:
            cc=np.column_stack([c[:k],c[1:k+1],c[2:k+2]]);sg=np.where(cc>0,2,np.where(cc<0,1,0));lab[:k]=sg@np.array([9,3,1]);dd[:k]=np.maximum(0,-np.cumsum(cc,axis=1).min(1))/100.
        for j in range(k,N+1):
            last=-1 if j==0 else out[u[j-1],1];starve[j]=int(((out[:,0]==3)&(anchors>last)).sum()>=3)
        return dict(state=HISTORY(c),next_three=lab,drawdown=dd,starvation=starve)

class CapitalBank:
    def __init__(self,month):
        self.models={};self.incomplete=[]
        for k in ('entry','exit','opportunity','wait'):
            paths=[CD/f'{k}_{month:02}_u{i}.txt' for i in range(4)]
            if k in ('entry','exit'):paths.append(CD/f'{k}_{month:02}_gap.txt')
            if all(p.exists() for p in paths):self.models[k]=[lgb.Booster(model_file=str(p)) for p in paths]
            elif any(p.exists() for p in paths):self.incomplete.append(k)
    def infer(self,kind,X):
        if kind not in self.models:return None
        X=np.ascontiguousarray(X,'f4');return np.column_stack([m.predict(X,num_threads=1) for m in self.models[kind]]).astype('f4') if len(X) else np.empty((0,len(self.models[kind])),'f4')

def opportunity_labels(t,close,cost,net,coverage,*,complete_population):
    if not complete_population:raise ValueError('Exact original approved schedule and complete fixed-delay parent/child receipts required')
    t=np.ascontiguousarray(t,'i8');close=np.ascontiguousarray(close,'i8');cost=np.ascontiguousarray(cost,'f8');net=np.ascontiguousarray(net,'f8');assert t.shape==close.shape==cost.shape==net.shape and np.all(t[1:]>=t[:-1]) and np.all(close>=t) and np.isfinite(net).all() and np.isfinite(cost).all()
    y=np.empty((len(t),4,4),'f4');ok=np.empty(len(t),'u1');OP.opportunity(*map(ptr,(t,close,cost,net,close)),len(t),int(coverage),ptr(y),ptr(ok));return y,ok.astype(bool)

def wait_labels(t,cost,pred,coverage,*,prior_oof):
    if not prior_oof:raise ValueError('Earlier genuinely out-of-time opportunity scores required')
    t=np.ascontiguousarray(t,'i8');cost=np.ascontiguousarray(cost,'f8');pred=np.ascontiguousarray(pred,'f4');assert t.shape==cost.shape and pred.shape==(len(t),5) and np.isfinite(pred).all() and np.all(t[1:]>=t[:-1]);y=np.empty((len(t),4),'f4');ok=np.empty(len(t),'u1');WT.wait_labels(*map(ptr,(t,cost,pred)),len(t),int(coverage),ptr(y),ptr(ok));return y,ok.astype(bool)

class CapitalReceiver:
    def __init__(self,seq,account=None):
        self.seq=seq;self.q=seq.q;self.bank=CapitalBank(seq.month);self.account=account;self.lanes={};self.cache={}
        # Independent matured virtual path histories, never account collateral.
        self.hist={}
        for book in (1,2):
            for side in (0,1):
                rs=[r for r in seq.frontier.records if (r['book'],r['side'])==(book,side) and int(r['fill'])<int(r['exit'])<int(r['ready'])<len(self.q) and int(cash(self.q,int(r['fill']),int(r['exit']),side))==int(r['cash'])]
                rs.sort(key=lambda r:(int(r['ready']),tuple(r['identity'])));ready=np.array([r['ready'] for r in rs],'i8');signed=np.array([r['cash'] for r in rs],'i8');self.hist[book,side]=(ready,HISTORY(signed),HISTORY(-signed if book==2 else signed))
    def packet(self,i):
        if i in self.cache:return self.cache[i]
        p=self.seq.packet(i);r=p['record'];b,s=int(r['book']),int(r['side']);f=int(r['fill']);j=p['j'];q=self.q
        A=cadence(q,[f-1],[s]);X=np.column_stack([p['X'],cadence(q,j,np.full(len(j),s,'i1'))]).astype('f4');assert A.shape==(1,38) and X.shape==(len(j),163)
        # Source entry labels require three original executable parent outcomes.
        # Exact virtual per-latency exits are research comparisons, never fills.
        known=np.array(r['reference_known'],bool);ref=np.asarray(r['reference_cash'],'f4')*.01;exits=np.asarray(self.seq.reference_exits.get(tuple(r['identity']),(-1,-1,-1)),'i8');ready=int(r['ready'])
        known &= (exits>f)&(exits<=ready)&(exits<len(q));
        if b==0:known &= p['valid']&(exits==int(r['exit']))&(ref==np.float32(r['cash']*.01))
        for k in np.flatnonzero(known):known[k]&=int(cash(q,f,int(exits[k]),s))==int(r['reference_cash'][k])
        obj=-1 if b==2 else 1;gap=None
        if known.all():gap=bool(np.any(self.seq.gap[exits]!=self.seq.gap[f]))
        forecast={k:self.bank.infer(k,A if k!='exit' else X) for k in ('entry','exit','opportunity','wait')}
        if forecast['opportunity'] is not None and forecast['wait'] is not None:forecast['wait_adjusted_reference']=forecast['opportunity']-np.maximum(0,forecast['wait'])
        if b==0:context=None if self.account is None else self.account.observe(np.r_[f-1,j])
        else:
            t,st,ob=self.hist[b,s];k=np.searchsorted(t,np.r_[f-1,j],'left');context=dict(count=k,signed_state=st[k],objective_state=ob[k],provenance='virtual_matured_path_history_not_account')
        out=dict(p=p,A=A,X=X,entry_known=known,entry_signed=ref,entry_objective=obj*ref,gap=gap,forecast=forecast,context=context);self.cache[i]=out;return out
    def connect(self):
        cnt=Counter();books={}
        for lane in self.seq.frontier.lane_map:
            key=ast.literal_eval(lane['key']);b,s=lane['teacher'];ps=[self.packet(i) for i in lane['paths']]
            if not ps:continue
            self.lanes[key]=dict(teacher=(b,s),paths=ps);c=Counter(paths=len(ps),events=sum(len(x['X']) for x in ps),entry_known=sum(int(x['entry_known'].all()) for x in ps),exit_known=sum(int((x['p']['known'].all(1)&x['p']['fixed_horizon_observed']).sum()) for x in ps),chain_context_rows=sum(1+len(x['X']) for x in ps if x['context'] is not None))
            for k in ('entry','exit','opportunity','wait','wait_adjusted_reference'):c[k+'_reference_rows']=sum(len(x['forecast'][k]) for x in ps if x['forecast'].get(k) is not None)
            cnt.update(c);books.setdefault(b,Counter()).update(c)
        return dict(cnt,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},available_banks=list(self.bank.models),incomplete_banks=self.bank.incomplete,account_chain_available=self.account is not None,authority_changed=False,fit_called=False)
    def fit_arguments(self,key,frontier_ms):
        ps=[x for x in self.lanes[key]['paths'] if self.q['t'][x['p']['record']['ready']]<frontier_ms];out={}
        entry=[x for x in ps if x['entry_known'].all()]
        if entry:
            A=np.concatenate([x['A'] for x in entry]);Y=np.stack([x['entry_objective'] for x in entry]);w=weights(np.arange(len(A)))
            for i,k in enumerate(K):out[f'entry_u{i}']=DeferredCall.bind(partial(LGB_FIT,rounds=20),A,UTILITY(Y+k).mean(1)-UTILITY(k),w)
            out['entry_gap']=DeferredCall.bind(partial(LGB_FIT,objective='binary',rounds=18),A,np.array([x['gap'] for x in entry],'f4'),w)
        X=[];Y=[];ids=[]
        for i,x in enumerate(ps):
            p=x['p'];ok=p['known'].all(1)&p['fixed_horizon_observed']
            if not ok.any():continue
            X.append(x['X'][ok]);Y.append(np.column_stack([p['objective_close'][ok],p['objective_hold'][ok]]));ids.extend([i]*int(ok.sum()))
        if X:
            A=np.concatenate(X);Y=np.concatenate(Y);w=weights(np.array(ids));
            for i,k in enumerate(K):out[f'exit_u{i}']=DeferredCall.bind(partial(LGB_FIT,rounds=20),A,(UTILITY(Y[:,:3]+k)-UTILITY(Y[:,3:]+k)).mean(1),w)
            # Exit gap head needs exact original paired gap labels; not inferred.
        return out
    def fit(self,*a,**k):raise PermissionError('Training disabled')
