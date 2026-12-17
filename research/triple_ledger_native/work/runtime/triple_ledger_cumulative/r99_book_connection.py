"""R99 original policy-value learner + independently keyed three-book connection.

No fitting, residual updates or order authority during assembly.  Source
reference and native book targets are different domains.  New book heads are
future fitted artifacts, never aliases of the original historical coefficients.
"""
from dataclasses import dataclass
from pathlib import Path
from collections import Counter, OrderedDict
from types import MappingProxyType
import ctypes as C
import inspect
import numpy as np
from scipy.linalg import solve
from v9_source import load
from v16_source import ROOT, RATE
from r99_gram_connection import HistoricalGram, digest

SIDES=tuple((b,s) for b in range(3) for s in range(2))
LANES=tuple((b,s,t,ts) for b,s in SIDES for t,ts in [(-1,0),*[(a,z) for a,z in SIDES if a!=b]])
ORIGINS=tuple((lane,role) for lane in LANES for role in ('own',) if lane[2]<0)+tuple((lane,role) for lane in LANES if lane[2]>=0 for role in ('own','peer'))
assert len(LANES)==30 and len(ORIGINS)==54
P=C.c_void_p

def immutable(x,dtype=None):
    a=np.ascontiguousarray(x,dtype=dtype)
    return np.frombuffer(a.tobytes(),a.dtype).reshape(a.shape)

def arguments(fn,*args,**kwargs):
    return inspect.signature(fn).bind(*args,**kwargs)

class SourceMath:
    def __init__(self):
        self.original=ROOT/'original_v16'; rng=np.random.default_rng(1624)
        self.lib=C.CDLL(str(ROOT/'r99_book_policy_counter.so'))
        self.lib.r99_book_counter.argtypes=[C.c_int]+[P]*9+[C.c_int,C.c_int64]+[P]*6
        self.lib.r99_book_counter.restype=None
        self.lib.policy_counter.argtypes=[C.c_int]+[P]*10;self.lib.policy_counter.restype=None
        self.lib.unified_route.argtypes=[C.c_int]+[P]*6+[C.c_int,P];self.lib.unified_route.restype=C.c_int
        self.r=load(self.original/'research.py',{'basis','statefeat','sample','fit','grade'},dict(A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4'),solve=solve,lib=self.lib,RATE=RATE))
        self.p=load(self.original/'policy_research.py',{'record','uroute','choose'},dict(lib=self.lib,basis=self.r['basis'],statefeat=self.r['statefeat'],sample=self.r['sample'],grade=self.r['grade']))
        self.p['__builtins__']=__builtins__
        self.history=HistoricalGram()
        self.residual=load(ROOT/'original_r99/run.py',{'residual'})['residual']
    def reference_score(self,mode,direct,actual,virtual):
        # Exact R99 unified original score.  Original loss-independent source
        # reference only. A loss specialist must not vote or veto this score.
        rt=RATE[mode];g=np.asarray(direct);ac=np.asarray(actual);vi=np.asarray(virtual)
        quality=g[...,0]+4*(g[...,1]-rt*g[...,2])-.15*g[...,3]
        return quality+.25*(np.clip(ac[...,1],0,1)-rt)+.10*np.clip(ac[...,0],-2,8)+.20*(np.clip(vi[...,0],0,1)-.5)
    def counter(self,dt,t,p,mask,score,th,cash,known,ready,book,cutoff):
        n=len(dt);out=np.empty((n,4),'f4');st=np.empty(n,'i4');chosen=np.empty(n,'i1');mature=np.empty(n,'i8');unresolved=np.empty(n,'i4');compared=np.empty(n,'i4')
        inp=[np.ascontiguousarray(a,d) for a,d in zip((dt,t,p,mask,score,th,cash,known,ready),('i8','i8','i1','i4','f4','f8','i4','u1','i8'))]
        self.lib.r99_book_counter(n,*[a.ctypes.data for a in inp],book,int(cutoff),*[a.ctypes.data for a in (out,st,chosen,mature,unresolved,compared)])
        return tuple(map(immutable,(out,st,chosen,mature,unresolved,compared)))
    def original_record(self,a,p,co,st,chosen,month,mode):
        """Historical original sampler and complete original 3-head fit interfaces."""
        return self.p['record'](a,p,co,st,chosen,month,mode)
    def original_fold(self,mode,month,history,cutoff_ms):
        """Pass exact already constructed original previous-month records.
        Original rolling-three-month fitting; the historical inverse bank is
        a separate immutable reference, never newly fitted here.
        """
        if not 2<=month<=9:raise ValueError('original warmup has no prior')
        expected=list(range(max(1,month-3),month))
        if [int(h[0]) for h in history]!=expected or any(h[1]>=cutoff_ms for h in history):raise ValueError('original chronological fold')
        result={}
        for s in range(2):
            for role,k,r in [('direct',0,180),('actual',2,220),('virtual',4,220)]:
                X=immutable(np.concatenate([h[2][s][k] for h in history]));Y=immutable(np.concatenate([h[2][s][k+1] for h in history]));result[s,role]=arguments(self.r['fit'],X,Y,r)
        return result
    def original_calibration(self,previous,config,cutoff_ms):
        """Bind the original choose() function; no threshold selection executed."""
        a,p,score,cf,ready=previous
        if len(ready)!=len(p) or not np.all(np.asarray(ready)<cutoff_ms):raise ValueError('calibration outcomes not mature')
        if score.shape!=(2,len(p),7,2):raise ValueError('original policy score surface')
        return arguments(self.p['choose'],a,p,score,cf,config)

@dataclass(frozen=True)
class Packet:
    identity: int
    fill: int
    book: int
    side: int
    signed_cash: int
    ready_ms: int

@dataclass(frozen=True)
class FittedHead:
    """Future independently trained head, with immutable original normal equations.
    No constructor manufactures a prior; reject source-frozen as a native prior.
    """
    origin: tuple
    mode: int
    role: str
    trained_before_ms: int
    weights: np.ndarray
    inverse: np.ndarray
    provenance: str
    basis_domain: str

    def __post_init__(self):
        if self.role not in ('direct','economic','orientation'):raise ValueError('invalid bank role')
        n,k={'direct':(318,4),'economic':(239,2),'orientation':(239,1)}[self.role]
        W=immutable(self.weights,'f8');G=immutable(self.inverse,'f8')
        if W.shape!=(n,k) or G.shape!=(n,n) or not np.isfinite(W).all() or not np.isfinite(G).all() or not np.allclose(G,G.T,rtol=0,atol=1e-8):raise ValueError('invalid bank geometry')
        np.linalg.cholesky(G)
        object.__setattr__(self,'weights',W);object.__setattr__(self,'inverse',G)

    def validate(self,origin,mode,role,decision_ms,*,require_corrected=True):
        if self.origin!=origin or self.mode!=mode or self.role!=role or self.provenance!='independent-native-book' or self.trained_before_ms>=decision_ms or self.basis_domain!=('native-nine-source' if require_corrected else 'original-frozen-basis'):raise ValueError('wrong or immature native model bank')
        return self.weights,self.inverse

@dataclass(frozen=True)
class Publication:
    mode: int
    origin: tuple
    decision_index: int
    decision_ms: int
    state: int
    trained_before_ms: int
    values: object

class R99BookConnection:
    """Same received offer identity and independently matured book outcomes.
    Both source schedules, seven reservation states, original 90s branch and
    125s maturity embargo, 120s rolling residual and original ridge signatures.
    The 54 origins do not share fitted state or substitute each other's labels.
    """
    def __init__(self,q,month,rows,thresholds,fallback,records,*,complete_offer_journal,source_domain,math=None):
        if not complete_offer_journal:raise ValueError('complete received offer journal required')
        self.math=math or SourceMath();self.q=q;self.month=int(month);self.domain=source_domain
        self.rows=rows;self.d=immutable([r['d'] for r in rows],'i8');self.f=self.d+1
        self.dt=immutable([r['dt'] for r in rows],'i8');self.t=immutable([r['t'] for r in rows],'i8');self.mask=immutable([r['mask'] for r in rows],'i4');self.p=immutable([r['p'] for r in rows],'i1');self.x=immutable([r['x'] for r in rows],'f4');self.branch=immutable([r['branch'] for r in rows],'f4')
        n=len(self.d)
        if n==0 or np.any(np.diff(self.d)<=0) or np.any(self.d<0) or np.any(self.f>=len(q)) or not np.array_equal(q['t'][self.d],self.dt) or not np.array_equal(q['t'][self.f],self.t) or self.x.shape!=(n,790) or self.branch.shape!=(n,2,7,2):raise ValueError('source identity, order or width')
        self.thresholds=immutable(thresholds,'f8');self.fallback=immutable(fallback,'?');self.index={int(x):i for i,x in enumerate(self.f)};self.basis=tuple(self.x[:,140+239*s:140+239*(s+1)] for s in range(2));self.raw_mask=immutable([r.get('raw_mask',r['mask']) for r in rows],'i4');self.has_true_masks=all('raw_mask' in r for r in rows)
        if self.has_true_masks:
            if np.any((self.raw_mask<0)|(self.raw_mask>511)):raise ValueError('invalid corrected nine-source mask')
            if not np.array_equal((self.raw_mask&255).astype('u1').view('i1').astype('i4'),self.mask):raise ValueError('historical versus corrected source provenance mismatch')
            native={'x':self.x[:,:140],'mask':self.raw_mask};self.native_basis=tuple(immutable(self.math.r['basis'](native,s)) for s in range(2))
        else:self.native_basis=self.basis
        self.records={};self.anchor_ids={};self.missing_source=[];self.original_native_records=tuple(dict(r) for r in records);self.complete_native_month=False
        cash=np.zeros((3,n,2),'i4');known=np.zeros((3,n,2),'u1');ready=np.full((3,n,2),np.iinfo('i8').max,'i8');identity=np.full(n,-1,'i8')
        for r in self.original_native_records:
            tid,b,s=map(int,r['identity']);fill=int(r['fill']);e=int(r['exit']);rd=int(r['ready']);c=int(r['cash'])
            if b not in range(3) or s not in range(2) or not 0<=fill<e<rd<len(q):raise ValueError('invalid native ledger record')
            expected=int(q['b'][e])-int(q['a'][fill])-2 if s==0 else int(q['b'][fill])-int(q['a'][e])-2
            if c!=expected:raise ValueError('signed executable cash mismatch')
            if b!=0 and (e<fill+2 or int(q['t'][e])-int(q['t'][fill])>30000):raise ValueError('virtual endpoint mismatch')
            if int(q['t'][rd])<=int(q['t'][fill])+32000:raise ValueError('unmatured native book')
            if fill not in self.index:self.missing_source.append((tid,b,s));continue
            i=self.index[fill];old=self.anchor_ids.setdefault(fill,tid)
            if old!=tid or known[b,i,s]:raise ValueError('ambiguous offer / native trade join')
            identity[i]=tid;cash[b,i,s]=c;known[b,i,s]=1;ready[b,i,s]=q['t'][rd];self.records[tid,b,s]=Packet(tid,fill,b,s,c,int(q['t'][rd]))
        self.cash=immutable(cash);self.known=immutable(known);self.ready=immutable(ready);self.identity=immutable(identity)
        self.cache=OrderedDict();self.jobs={};self.counters=OrderedDict()
    def source_book(self,mode,b,cutoff_ms):
        key=(mode,b,int(cutoff_ms))
        if key in self.counters:return self.counters[key]
        stop=int(np.searchsorted(self.dt,cutoff_ms,'left'));th=np.full(2,np.inf) if self.fallback[mode] else self.thresholds[mode]
        co,st,chosen,ready,unknown,compared=self.math.counter(self.dt[:stop],self.t[:stop],self.p[:stop,mode],self.mask[:stop],self.branch[:stop,mode],th,self.cash[b,:stop],self.known[b,:stop],self.ready[b,:stop],b,cutoff_ms)
        self.counters[key]=(stop,co,st,chosen,ready,unknown,compared)
        if len(self.counters)>12:self.counters.popitem(last=False)
        return self.counters[key]
    def lane(self,mode,origin,cutoff_ms):
        """All returned observations have both teacher and recipient maturity.
        Historical signed cash, objective cash and known flags are retained.
        Original direct-head unknown count is not silently relabeled as a zero trade.
        """
        key=(mode,origin,int(cutoff_ms))
        if key in self.cache:return self.cache[key]
        lane,role=origin;r,rs,t,ts=lane
        if origin not in ORIGINS:raise ValueError('invalid recipient origin')
        b,s=(r,rs) if role=='own' else (t,ts);stop,co,st,chosen,rd,unknown,compared=self.source_book(mode,b,cutoff_ms)
        k=self.known[b,:stop,s].astype(bool)&(self.ready[b,:stop,s]<cutoff_ms)
        if t>=0:k&=self.known[r,:stop,rs].astype(bool)&self.known[t,:stop,ts].astype(bool)&(self.ready[r,:stop,rs]<cutoff_ms)&(self.ready[t,:stop,ts]<cutoff_ms)
        ix=np.flatnonzero(k);value=self.cash[b,:stop,s].astype('f4')/100.;obj=-value if b==2 else value
        Y=np.column_stack([obj[ix],obj[ix]>0]).astype('f4')
        # Direct policy target: independent observed book economics, original
        # four-component opportunity-cost formula, exact seven-state basis.
        # Unresolved branch comparisons remain explicit.  Complete strict
        # teacher inputs are separate from original known-contribution labels.
        eligible=k&(st>=0)&(rd>=0)&(rd<cutoff_ms)&(self.t[:stop]-self.dt[:stop]<=2000)
        di=np.flatnonzero(eligible);dy=np.column_stack([obj[di]-co[di,0]/100.,(obj[di]>0).astype('f4')-co[di,1],1-co[di,2],-co[di,3]]).astype('f4');dx=self.math.r['statefeat'](self.native_basis[s][di],st[di]) if len(di) else np.empty((0,self.native_basis[s].shape[1]+7+3*24),'f4');valid=unknown[di]==0
        direct_ix=di[valid];direct_x=dx[valid];direct_y=dy[valid]
        orient_ix=np.empty(0,'i8');orient_y=np.empty((0,1),'f4')
        if b!=0:
            pair=self.cash[b,:stop].astype('f4');val=-pair if b==2 else pair
            good=k&np.all(self.known[b,:stop]>0,axis=1)&np.all(self.ready[b,:stop]<cutoff_ms,axis=1)&(val.max(1)>0)&(val[:,0]!=val[:,1]);orient_ix=np.flatnonzero(good);orient_y=(val[orient_ix].argmax(1)==s).astype('f4')[:,None]
        arrays={'economic':(ix,self.native_basis[s][ix],Y),'direct':(direct_ix,direct_x,direct_y)}
        if b!=0:arrays['orientation']=(orient_ix,self.native_basis[s][orient_ix],orient_y)
        jobs={name:arguments(self.math.r['fit'],immutable(X),immutable(Y),180 if name=='direct' else 220) for name,(j,X,Y) in arrays.items() if len(j)}
        # Retain matched recipient/teacher evidence, not a duplicated label
        # masquerading as an independently trained reciprocal channel.
        pairs=None
        if t>=0:pairs=immutable(np.column_stack([self.identity[ix],self.f[ix],self.cash[r,ix,rs],self.cash[t,ix,ts],self.ready[r,ix,rs],self.ready[t,ix,ts]]),'i8')
        ans={'source_book':(b,s),'identity':immutable(self.identity[ix]),'signed_cash':immutable(self.cash[b,ix,s]),'ready_ms':immutable(self.ready[b,ix,s]),'rows':{k:tuple(map(immutable,v)) for k,v in arrays.items()},'direct_all':tuple(map(immutable,(di,dx,dy,valid,unknown[di],compared[di]))),'pairs':pairs,'jobs':MappingProxyType(jobs),'status':'CONNECTED_INPUTS' if len(jobs)==len(arrays) else 'CENSORED_OR_EMPTY_SUPPORT'}
        self.cache[key]=ans
        if len(self.cache)>108:self.cache.popitem(last=False)
        return ans
    def native_fit_arguments(self,mode,origin,cutoff_ms):return self.lane(mode,origin,cutoff_ms)['jobs']
    def native_fold_arguments(self,mode,origin,history,cutoff_ms):
        """Chronological rolling three-month native fitting input, original caps.
        This binds the original ridge function; it never calls it.  Each
        history is its own received month and origin. No future peer values.
        """
        if not history or len(history)>3 or len({h.month for h in history})!=len(history):raise ValueError('invalid rolling history')
        if any(not h.complete_native_month or h.month>=self.month or int(h.q['t'][-1])>=cutoff_ms or h.has_true_masks!=self.has_true_masks for h in history) or [h.month for h in history]!=list(range(self.month-len(history),self.month)):raise ValueError('nonchronological native fit population')
        grouped={}
        for h in history:
            # Original record uses 15k parent + 22k other direct rows, 16k
            # selected economic rows, 20k unique-positive side rows.
            a=h.lane(mode,origin,int(h.q['t'][-1])+1);rng=np.random.default_rng(8800+100*mode+h.month);sample=h.math.r['sample']
            for role,(ix,X,Y) in a['rows'].items():
                ii=np.arange(len(ix));
                if role=='direct':jj=np.r_[sample(ii[h.p[ix,mode]>=0],15000,rng),sample(ii[h.p[ix,mode]<0],22000,rng)]
                else:jj=sample(ii,16000 if role=='economic' else 20000,rng)
                if len(jj):grouped.setdefault(role,[]).append((X[jj],Y[jj]))
        return {role:arguments(self.math.r['fit'],immutable(np.concatenate([x for x,y in v])),immutable(np.concatenate([y for x,y in v])),180 if role=='direct' else 220) for role,v in grouped.items()}
    def publish(self,mode,origin,decision_index,state,banks):
        """First-stage independent forecast publication. No residual update.
        Strict native bank provenance: original reference weights are forbidden.
        """
        now=int(self.dt[decision_index]);b,s=self.lane_identity(origin);x=self.native_basis[s][decision_index];roles=('direct','economic') if b==0 else ('direct','economic','orientation');out={}
        for role in roles:
            bank=banks[(mode,origin,role)];W,G=bank.validate(origin,mode,role,now,require_corrected=self.has_true_masks)
            v=self.math.r['statefeat'](x[None,:],np.array([state]))[0] if role=='direct' else x
            out[role]=immutable(v@W)
        return Publication(mode,origin,decision_index,now,state,max(banks[(mode,origin,r)].trained_before_ms for r in roles),MappingProxyType(out))
    @staticmethod
    def lane_identity(origin):
        if origin not in ORIGINS:raise ValueError('unknown native recipient origin')
        lane,role=origin
        return lane[:2] if role=='own' else lane[2:]
    def prior_update_arguments(self,mode,origin,role,decision_index,bank,state=None):
        """Exact original Woodbury callable binding, not a residual execution.
        For 318-D direct state the same original statefeat() is used; no identity prior.
        """
        if not 0<=decision_index<len(self.d):raise ValueError('decision index')
        now=int(self.dt[decision_index]);W,G=bank.validate(origin,mode,role,now,require_corrected=self.has_true_masks);a=self.lane(mode,origin,now);ix,X,Y=a['rows'][role];mask=(self.t[ix]>now-120000)&(ix<decision_index);x=self.native_basis[a['source_book'][1]][decision_index]
        if role=='direct':
            if state not in range(7):raise ValueError('reservation state')
            x=self.math.r['statefeat'](x[None,:],np.array([state]))[0]
        X=immutable(X[mask]);Y=immutable(Y[mask]);return self.math.history._update_signature.bind(X,W,immutable(x),np.arange(len(X)),Y,G)
    def adaptive_forecast_arguments(self,mode,origin,decision_index,state,banks):
        """Complete original rolling residual call plan, including the direct
        reservation state. No call is executed by the assembly driver."""
        if state not in range(7):raise ValueError('invalid reservation state')
        b,_=self.lane_identity(origin);roles=('direct','economic') if b==0 else ('direct','economic','orientation')
        return MappingProxyType({role:(self.math.residual,self.prior_update_arguments(mode,origin,role,decision_index,banks[(mode,origin,role)],state)) for role in roles})
    def adaptive_publication(self,mode,origin,decision_index,state,banks,*,authorized=False):
        """Original residual inference consumer, strictly disabled during assembly.
        No original prior may stand in for an independently trained book bank."""
        if not authorized:raise PermissionError('adaptive inference disabled during connection-only assembly')
        jobs=self.adaptive_forecast_arguments(mode,origin,decision_index,state,banks)
        out={k:immutable(fn(*arg.args,**arg.kwargs)) for k,(fn,arg) in jobs.items()}
        return Publication(mode,origin,decision_index,int(self.dt[decision_index]),state,max(banks[(mode,origin,r)].trained_before_ms for r in jobs),MappingProxyType(out))
    def original_reference_query(self,mode,i,state):
        """The original fitted three-head reference is distinct from native banks."""
        if state not in range(7):raise ValueError('reservation state')
        if self.month==1:return None
        now=int(self.dt[i]);scores=[];heads=[]
        for s in range(2):
            x=self.basis[s][i];g=self.math.r['statefeat'](x[None,:],np.array([state]))[0]
            d=g@self.math.history.prior(mode,self.month,'direct',s,now).weights;a=x@self.math.history.prior(mode,self.month,'actual',s,now).weights;v=x@self.math.history.prior(mode,self.month,'virtual',s,now).weights
            scores.append(float(self.math.reference_score(mode,d,a,v)));heads.append((d,a,v))
        return {'scores':immutable(scores),'heads':heads,'fallback':bool(self.fallback[mode]),'source':'original-frozen-reference','authority_changed':False}
    def receipt(self,cutoff_ms):
        count=Counter();by={};all_jobs=0;roles=Counter();empty=[]
        # Count complete native recipient populations without retaining all 108
        # large feature/target batches. Original lane callables remain available.
        for mode in range(2):
            for origin in ORIGINS:
                key=(mode,origin,int(cutoff_ms));cached=key in self.cache
                a=self.lane(mode,origin,cutoff_ms);b,s=a['source_book'];j=a['jobs'];all_jobs+=len(j);roles.update(j.keys());count['economic_rows']+=len(a['rows']['economic'][0]);count['complete_direct_rows']+=len(a['rows']['direct'][0]);count['direct_known_contribution_rows']+=len(a['direct_all'][0]);count['censored_direct_rows']+=int((~a['direct_all'][3]).sum());count['matched_peer_rows']+=0 if a['pairs'] is None else len(a['pairs']);by[str((mode,origin))]={'economic':len(a['rows']['economic'][0]),'direct':len(a['rows']['direct'][0]),'orientation':len(a['rows'].get('orientation',((),))[0]),'bindings':list(j)}
                if a['status']!='CONNECTED_INPUTS':empty.append(str((mode,origin)))
                if not cached:self.cache.pop(key,None)
        return dict(count,source_domain=self.domain,corrected_nine_source_basis=self.has_true_masks,unique_book_records=len(self.records),missing_source_records=len(self.missing_source),source_offers=len(self.d),recipient_lanes=len(LANES),recipient_origins=len(ORIGINS),schedule_origins=2*len(ORIGINS),deferred_native_bindings=all_jobs,bindings_by_role=dict(roles),empty_or_censored_origins=empty,by_origin=by,fit_called=False,residual_called=False,authority_changed=False)
