"""R99 chronological pretraining orchestration. Additive; no fit or order calls.
Full-month native inputs must be produced by a completed ordinary replay, not
merely a full-length quote tape paired with an incomplete offer journal.
"""
from pathlib import Path
from functools import lru_cache
from types import MappingProxyType
import json, os
import numpy as np
from r99_book_connection import ORIGINS, SIDES, immutable, arguments
from r99_month_carry import save, load, complete_native_month, PINS, NATIVE
from r99_gram_connection import digest
from r99_reciprocal_runtime import ReciprocalR99
from v16_source import CONFIG

class CarryStore:
    def __init__(self,directory,raw):
        self.directory=Path(directory); self.raw=Path(raw)
    def _paths(self,m):
        a=self.directory/f'r99_m{m:02}.npz';return a,a.with_suffix('.json')
    def commit(self,c,source_tape,*,frontier,offer_count,record_count,execution_finished,execution_parity):
        if not (execution_finished and execution_parity and frontier==len(c.q)-1 and offer_count==len(c.d) and record_count==len(c.original_native_records) and complete_native_month(c,source_tape)):
            raise ValueError('completed ordinary native month, exact replay frontier and execution parity required')
        a,b=self._paths(c.month)
        if a.exists() or b.exists():
            if not (a.exists() and b.exists()):raise ValueError('incomplete existing carry; preserve for recovery')
            old=self.read(c.month)
            for name in ('d','dt','t','raw_mask','p','x','branch','cash','known','ready','identity'):
                if not np.array_equal(getattr(old,name),getattr(c,name)):raise ValueError('carry conflict; predecessor not overwritten')
            return json.loads(b.read_text())
        r=save(c,a,source_tape);r.update(frontier=int(frontier),execution_finished=True,execution_parity=True,domain=NATIVE,quote_hash=PINS[f'month{c.month:02}.bin'])
        tmp=b.with_suffix('.json.tmp');tmp.write_text(json.dumps(r,indent=2)+'\n');os.replace(tmp,b);return r
    @lru_cache(maxsize=3)
    def read(self,m):
        a,b=self._paths(m)
        r=json.loads(b.read_text());q=self.raw/f'month{m:02}.bin'
        if not(r['month']==m and r['domain']==NATIVE and r['execution_finished'] and r['execution_parity'] and r['frontier']==r['quotes']-1 and r['quote_hash']==PINS[q.name] and not r['fit_called']):raise ValueError('unqualified carry receipt')
        c=load(a,q,r['sha256'])
        if (len(c.q),len(c.d),len(c.original_native_records))!=(r['quotes'],r['offers'],r['native_records']):raise ValueError('carry population mismatch')
        # The authenticated loader restores the legacy data layout; retain its
        # exact verified arrays but attach the corrected maturity-clock consumer.
        from r99_operational_port import OperationalR99BookConnection
        restored=OperationalR99BookConnection.__new__(OperationalR99BookConnection)
        restored.__dict__.update(c.__dict__)
        return restored
    def required(self,m):
        return tuple(range(max(1,m-3),m))
    def availability(self,m):
        return {k:all(p.is_file() for p in self._paths(k)) for k in self.required(m)}
    def history(self,m):
        a=self.availability(m)
        if not all(a.values()):raise FileNotFoundError(f'missing complete native months: {[k for k,v in a.items() if not v]}')
        return tuple(self.read(k) for k in a)

class ChronologicalR99:
    """One plan per actual recipient and schedule. No implicit warmup substitutes.
    Cooperative forecasts are keyed by source month *and* source decision, so
    the same ordinal in successive months cannot collide.
    """
    def __init__(self,connection,store):self.c=connection;self.store=store
    def earlier(self):
        h=self.store.history(self.c.month)
        if tuple(x.month for x in h)!=self.store.required(self.c.month):raise ValueError('wrong chronological fold')
        return h
    def native_jobs(self,mode,origin):
        if mode not in (0,1) or origin not in ORIGINS:raise ValueError('recipient identity')
        h=self.earlier()
        if not h:return MappingProxyType({})
        return MappingProxyType(self.c.native_fold_arguments(mode,origin,h,int(self.c.q['t'][0])))
    def plans(self):
        # Authenticate each complete prior month once per rolling fold; the
        # original source labels and sampling remain exactly as before.
        history=self.earlier()
        cutoff=int(self.c.q['t'][0])
        for mode in (0,1):
            for o in ORIGINS:
                jobs=MappingProxyType(self.c.native_fold_arguments(mode,o,history,cutoff)) if history else MappingProxyType({})
                try:yield mode,o,jobs
                finally:
                    for h in history:h.cache.clear()

    def cooperative_job(self,mode,receiver,publication_provider=None):
        if receiver not in SIDES or mode not in (0,1):raise ValueError('receiver identity')
        X=[];Y=[];used=[];fn=None
        for h in self.earlier():
            r=ReciprocalR99(h)
            if publication_provider is None:
                if h.month==1:continue # original no-model warmup
                with self.store.forward_evidence(h.month) as evidence:
                    ix,job=r.fit_arguments(mode,receiver,int(h.q['t'][-1])+1,evidence.publications(mode,receiver))
            else:
                pub=publication_provider(h.month,mode,receiver)
                if not pub:
                    if h.month==1:continue # original no-model warmup
                    raise ValueError(f'missing independently produced forward publications for month {h.month}')
                ix,job=r.fit_arguments(mode,receiver,int(h.q['t'][-1])+1,pub)
            a,b,reg=job.args;X.append(a);Y.append(b);used.extend((h.month,int(i)) for i in ix);fn=r.fit_function
        if not used:raise ValueError('no genuine preceding native out-of-fit cooperative publications')
        return tuple(used),arguments(fn,immutable(np.concatenate(X)),immutable(np.concatenate(Y)),180)
    def receipt(self):
        return dict(required_months=list(self.store.required(self.c.month)),available=self.store.availability(self.c.month),native_fold_interface=True,cooperative_fold_interface=True,fit_called=False,authority_changed=False)

class FiveVariantRouter:
    """Exact original one-step capacity consumers, no order API. The same
    router is used by reference qualification and future independent forecasts.
    None represents original no-threshold fallback; +inf is legal no-source
    threshold, unlike NaN or -inf. Inputs are chronological and explicit.
    """
    def __init__(self,core):
        self.core=core;self.slots=np.full((2,5,3),-1,'i8');self.last=np.full(2,-1,'i8')
    @staticmethod
    def state(slots,now):
        n=int(np.sum(slots<now))
        if n==0:return -1
        if n==3:return 6
        r=int(np.min(slots[slots>=now]-now));return (n-1)*3+(0 if r<5000 else 1 if r<15000 else 2)
    def step(self,mode,now,t,parent,corrected,mask,thresholds,score_provider):
        if mode not in (0,1) or now<self.last[mode] or t<now or parent not in (-1,0,1) or corrected not in (-1,0,1):raise ValueError('invalid received offer')
        if set(thresholds)!={x[0] for x in CONFIG}:raise ValueError('incomplete variant calibration')
        mask=np.ascontiguousarray(mask,'i4')
        if mask.shape!=(2,):raise ValueError('invalid source membership')
        # Prevalidate every input and collect scores before committing state.
        cache={};spec=[]
        for v,(name,um,kind,correct) in enumerate(CONFIG):
            th=thresholds[name];st=self.state(self.slots[mode,v],now)
            if th is None:spec.append((name,um,kind,correct,st,None,None));continue
            th=np.ascontiguousarray(th,'f8')
            if th.shape!=(2,) or np.isnan(th).any() or np.isneginf(th).any():raise ValueError('invalid calibration threshold')
            scores=None
            if st>=0 and t-now<=2000:
                if st not in cache:
                    z=np.asarray(score_provider(st),'f4')
                    if z.shape!=(2,2) or not np.isfinite(z).all():raise ValueError('invalid reciprocal score surface')
                    cache[st]=z
                scores=np.zeros((7,2),'f4');scores[st]=cache[st][kind]
            spec.append((name,um,kind,correct,st,th,scores))
        out={}
        for v,(name,um,kind,correct,st,th,scores) in enumerate(spec):
            # Original fallback is unchanged parent, including original no-model month.
            if th is None:out[name]=parent;continue
            if scores is None:out[name]=-1;continue
            out[name]=int(self.core.v16_step(self.slots[mode,v].ctypes.data,now,t,corrected if correct else parent,mask.ctypes.data,scores.ctypes.data,th.ctypes.data,3,int(um==0),um))
        self.last[mode]=now
        return MappingProxyType(out)

# The original fitter returns coefficients only. The later residual consumer
# requires the exact matching regularized inverse; expose its construction as
# a deferred training operation, never execute it in assembly.
def native_head_output(fit_job, *, fit_function=None,origin,mode,role,trained_before_ms,authorized=False):
    if not authorized:raise PermissionError('training disabled during assembly')
    from r99_book_connection import FittedHead
    X,Y,r=fit_job.args
    if fit_function is None:raise ValueError('original source fit callable required')
    from scipy.linalg import solve
    G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=r;G[0,0]-=r-1
    weights=fit_function(*fit_job.args,**fit_job.kwargs)
    inverse=solve(G,np.eye(len(G)),assume_a='pos')
    return FittedHead(origin,mode,role,trained_before_ms,immutable(weights),immutable(inverse),'independent-native-book','native-nine-source')

class NativeCalibration:
    """Original quantiles, candidate pairs and quality/volume/cash objectives;
    a native side-specific grade avoids manufacturing opposite Actual outcomes.
    Unknown action cash remains unresolved, as in the original grade; support
    counts are provided separately for later training evaluation.
    """
    def __init__(self,connection):self.c=connection
    @staticmethod
    def grade(a,o):
        i=np.flatnonzero(o>=0);s=o[i];k=a['known'][i,s];v=a['cash'][i,s][k]
        return len(i),int((v>0).sum()),int(v.sum(dtype='i8'))
    def bind(self,mode,score_tape,corrected,*,decision_first_ms):
        from v9_source import load
        from r99_book_connection import ROOT
        c=self.c
        if not c.complete_native_month:raise ValueError('complete native calibration month required')
        now=np.asarray(c.dt);scores=np.asarray(score_tape['scores'],'f4');cutoff=np.asarray(score_tape['trained_before_ms'],'i8');corrected=np.asarray(corrected,'i1')
        if score_tape['provenance']!='independent-native-forward-calibration' or int(score_tape['month'])!=c.month or scores.shape!=(2,len(now),7,2) or cutoff.shape!=now.shape or np.any(cutoff>=now) or int(c.q['t'][-1])>=decision_first_ms or not np.isfinite(scores).all() or corrected.shape!=now.shape or np.any(~np.isin(corrected,[-1,0,1])):raise ValueError('genuine complete preceding-month native forward calibration required')
        a={'dt':c.dt,'t':c.t,'mask':c.raw_mask,'known':(c.known[0]>0)&(c.ready[0]<decision_first_ms),'cash':c.cash[0]}
        p=immutable(c.p[:,mode],'i1');cf=immutable(corrected,'i1');score=immutable(scores)
        choose=load(ROOT/'original_v16/policy_research.py',{'choose'},dict(np=np,grade=self.grade,uroute=c.math.p['uroute']))['choose']
        conf=[('R98_policy_value',0,'quality',0),('R99_unified',1,'quality',0),('R100_cooperative',0,'quality',1),('R100_volume',0,'volume',1),('R100_cash',1,'cash',0)]
        return MappingProxyType({cfg[0]:(choose,arguments(choose,a,p,score,cf,cfg)) for cfg in conf})

class ForwardR99:
    """Deferred end-to-end native bank/forecast factory. No assembly call
    creates a trained bank or forecasts a future month. An authorized later
    research runner supplies the genuinely independently fitted bank set.
    The source month and ordinal accompany every publication population.
    """
    def __init__(self,chronology):self.chronology=chronology;self.c=chronology.c
    def book_bank(self,mode,origin,role,*,authorized=False):
        if not authorized:raise PermissionError('training disabled during assembly')
        job=self.chronology.native_jobs(mode,origin)[role]
        h=self.chronology.earlier();end=int(h[-1].q['t'][-1]);return native_head_output(job,fit_function=self.c.math.r['fit'],origin=origin,mode=mode,role=role,trained_before_ms=end,authorized=True)
    def cooperative_bank(self,mode,receiver,publication_provider=None,*,authorized=False):
        if not authorized:raise PermissionError('training disabled during assembly')
        from r99_reciprocal_runtime import CooperativeHead
        used,job=self.chronology.cooperative_job(mode,receiver,publication_provider);X=job.args[0];W=self.c.math.r['fit'](*job.args,**job.kwargs);end=int(self.chronology.earlier()[-1].q['t'][-1]);return CooperativeHead(receiver,mode,end,X.shape[1],immutable(W),'native-nine-source','independent-native-cooperative')
    def publications(self,mode,i,state,banks,*,authorized=False):
        if not authorized:raise PermissionError('independent adaptive inference disabled during assembly')
        return MappingProxyType({o:self.c.adaptive_publication(mode,o,i,state,banks,authorized=True) for o in ORIGINS})
    def cooperative_teacher_publications(self,mode,receiver,banks,*,authorized=False):
        """Only native matured own direct target queries become teacher inputs.
        The forecast itself is computed at its original received frontier.
        """
        if not authorized:raise PermissionError('independent adaptive inference disabled during assembly')
        c=self.c;origin=((receiver[0],receiver[1],-1,0),'own');end=int(c.q['t'][-1])+1;lane=c.lane(mode,origin,end);ix=lane['rows']['direct'][0];_,_,states,_,_,_,_=c.source_book(mode,receiver[0],end);r=ReciprocalR99(c);out={}
        for i in ix:
            i=int(i);st=int(states[i]);out[mode,i,st,receiver]=MappingProxyType({o:c.adaptive_publication(mode,o,i,st,banks,authorized=True) for o in r.origins[receiver]})
        return MappingProxyType(out)
    def calibration_surface(self,mode,banks,cooperative_banks,*,authorized=False):
        if not authorized:raise PermissionError('independent adaptive inference disabled during assembly')
        if not self.c.complete_native_month:raise ValueError('complete native calibration month required')
        c=self.c;r=ReciprocalR99(c);out=np.empty((2,len(c.d),7,2),'f4');cutoff=max([b.trained_before_ms for b in banks.values()]+[b.trained_before_ms for b in cooperative_banks.values()]);
        if cutoff>=int(c.dt[0]):raise ValueError('in-fit calibration banks')
        for i in range(len(c.d)):
            for st in range(7):out[:,i,st]=r.policy_variants(mode,i,st,self.publications(mode,i,st,banks,authorized=True),cooperative_banks)
        return MappingProxyType({'scores':immutable(out),'trained_before_ms':immutable(np.full(len(c.d),cutoff,'i8')),'month':c.month,'provenance':'independent-native-forward-calibration'})
