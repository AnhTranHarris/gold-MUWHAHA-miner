"""Additive HFT02/03 pretraining receiver. Original formulas, frozen research
policies, and native book-specific teaching inputs are distinct. No fitting."""
from pathlib import Path
from types import SimpleNamespace, FunctionType
from inspect import signature
from dataclasses import dataclass
from collections import Counter
import ast, ctypes as C, json
import numpy as np
from h04_pretraining import W, original_defs, ro
from h06r_cycles123_connection import Cycle123Receiver, sha, gaps, freeze
P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
D=W/'original_hft'; B2=D/'HFT02'; B3=D/'HFT03'

def lib(name, signatures):
    l=C.CDLL(str(name))
    for n,args in signatures.items():
        f=getattr(l,n);f.argtypes=args;f.restype=None
    return l

def namespace(path,names,constants,**kw):
    return SimpleNamespace(**original_defs(path,names,constants,dict(np=np,C=C,ptr=ptr,P=P,I=I,**kw)))

R=namespace(D/'DDEI06/research.py',('grade',),(),LAT=[0,250,1000])
R.LAT=[0,250,1000]
H={}
V={}
M={}
A3={}
C3={}
S3={}
for loss in (False,True):
    dll=lib(W/'hft01_loss_observer.so' if loss else D/'HFT01/native.so',{'counts':[P,I,P,I,P],'extract':[P,I,P,P,I]+[P]*8+[I]})
    H[loss]=namespace(D/'HFT01/run.py',('extract','subset'),(),DLL=dll,DIMS=96,A=11,L=3,H=7,M=8)
    target=lib(W/('hft02_loss_target.so' if loss else 'hft02_target_original.so'),{'labels':[P,I,P,P,I]+[P]*5,'policy':[P,I,P,P,I]+[P]*6+[I,P]})
    rr=SimpleNamespace(LAT=R.LAT,grade=R.grade)
    V[loss]=namespace(B2/'develop.py',('make','base','ridge','groups','design','train','predict','replay','gap'),('A','LAT','F','POL'),H=H[loss],R=rr,L=target)
    hand=lib(W/('hft02_loss_handoff.so' if loss else 'hft02_handoff_original.so'),{'micro_labels':[P,I,P,P,I]+[P]*5,'handoff':[P,I,P,P,I]+[P]*7+[I,C.c_float,P,P]})
    M[loss]=namespace(B2/'refine.py',('micro','shortfit','shortpred','run'),(),H=H[loss],R=rr,V=V[loss],L=hand)
    action=lib(W/'hft03_action_original.so',{'policy3':[P,I,P,P,I]+[P]*9+[I,P,P]})
    A3[loss]=namespace(B3/'run03.py',('context','forecasts','stats','scores','replay'),(),H=H[loss],R=rr,V=V[loss],L=action)
    contract=lib(W/('hft03_loss_contracts.so' if loss else 'hft03_contracts_original.so'),{'label3':[P,I,P,P,I,P,P,P,P,I,P,P,P],'overlay3':[P,I,P,P,I]+[P]*6+[I,P,P]})
    C3[loss]=namespace(B3/'refine03.py',('design','choose_rows','labels','train','predict','replay'),('F',),A=A3[loss],V=V[loss],H=H[loss],R=rr,L=contract,NA=8)
    S3[loss]=namespace(B3/'preserve03.py',('fitheads','predict'),(),A=A3[loss],B=C3[loss],V=V[loss],H=H[loss],R=rr,NA=8)
MEM=lib(W/'hft02_memory_original.so',{'online':[P,I,P,P,I]+[P]*6+[I,P,P]})
TEACH=lib(W/'hft02_teacher_original.so',{'teacher':[P,I,P,P,P,I,P]})

def pin_bank(folder,name):
    pins={Path(n).name:h for h,n in (line.split(maxsplit=1) for line in (folder/'SHA256SUMS').read_text().splitlines() if line.strip())}
    # Some paths are nested; match full basename only in these flat source directories.
    expected=pins.get(name)
    if expected is None:raise ValueError(f'Original pin missing: {folder}/{name}')
    assert sha(folder/name)==expected,(folder,name)
    if name.endswith('.json'):return json.loads((folder/name).read_text())
    with np.load(folder/name,allow_pickle=False) as z:return {k:ro(z[k]) for k in z.files}

class Frozen:
    def __init__(self,m):
        self.month=m
        if m==1:raise ValueError('Original HFT02/03 January is teacher-only; no invented frozen models')
        a=pin_bank(B2,f'model_{m}.npz');self.tc={g:a[f't_{g}'] for g in range(4)};self.co={(k,g):tuple(a[f'{k}_{g}_{i}'] for i in range(2)) for k in ('slow','fast','teacher') for g in range(4)}
        self.gate=pin_bank(B2,f'gate_{m}.json');a=pin_bank(B2,f'micro_model_{m}.npz');self.micro={g:tuple(a[f'{g}_{i}'] for i in range(2)) for g in range(4)};self.micro_gate=pin_bank(B2,f'micro_gate_{m}.json')
        a=pin_bank(B3,f'fit_{m}.npz');self.volcut=float(a['volcut']);self.stats=a['st'];self.trend_gate=pin_bank(B3,f'gate_{m}.json');a=pin_bank(B3,f'contract_model_{m}.npz');self.contract={g:tuple(a[f'{g}_{i}'] for i in range(2)) for g in range(4)};self.cg=pin_bank(B3,f'contract_gate_{m}.json');a=pin_bank(B3,f'preserve_model_{m}.npz');self.preserve={g:a[str(g)] for g in range(4)};self.pg=pin_bank(B3,f'preserve_gate_{m}.json')
    def two(self,q,z):
        v=V[False];p=v.predict(z,self.tc,self.co);short=M[False].shortpred(z,self.micro);out={name:v.replay(q,z,p,name,self.gate[name]) for name in v.POL};diag={}
        for mode,name in ((0,'teacher_memory_control'),(1,'actual_memory'),(2,'dual_memory')):
            sc,ac=p['teacher',1];th=np.full(4,self.gate['teacher_matrix'],'f4');rr=np.full(len(z['f']),-1,'i4');d=np.zeros(8,'i8');MEM.online(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(rr),ptr(z['off']),ptr(z['o']),ptr(z['x']),ptr(sc),ptr(ac),ptr(th),mode,ptr(rr),ptr(d));out[name]=rr;diag[name]=d
        for mode,name in ((1,'profit_handoff'),(2,'loss_handoff'),(3,'combined_handoff')):out[name],diag[name]=M[False].run(q,z,p,short,self.gate['teacher_matrix'],mode,self.micro_gate[str(mode)])
        return p,short,out,diag
    def three(self,q,z):
        a=A3[False];c=C3[False];s=S3[False];b,reg,p,tar,t,v=a.scores(q,z,self.tc,self.co,self.volcut,self.stats);req={};diag={}
        for mode,name in ((0,'regime'),(1,'actual'),(2,'dual')):req[name],diag[name]=a.replay(q,z,reg,p,tar,t,v,self.trend_gate[name],mode)
        pp=c.predict(q,z,self.tc,self.volcut,self.contract);ex=s.predict(q,z,self.tc,self.volcut,self.contract,self.preserve)
        for mode,name in ((1,'recovery'),(2,'profit'),(5,'extend_loss'),(6,'extend_profit')):req[name],diag[name]=c.replay(q,z,pp,[self.cg[name]]*4,mode)
        req['combined'],diag['combined']=c.replay(q,z,pp,[self.cg['recovery'],self.cg['profit']]*2,3)
        for name,pred in ex.items():
            for mode,role in ((1,'loss'),(2,'profit')):req[name+'_'+role],diag[name+'_'+role]=c.replay(q,z,pred,[self.pg[name+'_'+role]]*4,mode)
            req[name+'_combined'],diag[name+'_combined']=c.replay(q,z,pred,[self.pg[name+'_loss'],self.pg[name+'_profit']]*2,3)
        # Original transfer03 mixed protection combines role-specific *causal action rows*.
        # See original transfer03.py; no hindsight min of exits.
        isprofit=z['x'][:,0]>0;mix=tuple(np.ascontiguousarray(np.where(isprofit,x,y)) for x,y in zip(ex['ledger'],ex['protected']))
        req['transfer_mixed'],diag['transfer_mixed']=c.replay(q,z,mix,[self.pg['protected_loss'],self.pg['ledger_profit']]*2,3)
        return (b,reg,p,tar,t,v),pp,ex,req,diag

@dataclass(frozen=True)
class DeferredCall:
    function: object
    bound: object
    prior_role: str = 'native-book'
    @classmethod
    def bind(cls, fn, *args, prior_role='native-book'):
        return cls(fn,signature(fn).bind(*args),prior_role)

def clone(fn,**updates):
    """Same original bytecode; only book-specific observed data providers change."""
    env=dict(fn.__globals__);env.update(updates)
    return FunctionType(fn.__code__,env,fn.__name__,fn.__defaults__,fn.__closure__)

def subset_events(z,limit):
    # single path; original row order and widths unchanged
    take=np.flatnonzero(z['o']<=limit);n=len(take);out=dict(z)
    for k in ('x','o','y','k','i','z','zk'):
        if len(z[k])==len(z['o']):out[k]=ro(z[k][take])
    out['off']=np.array([0,n],'i8');return out

def concatenate(zs):
    if not zs:raise ValueError('empty path batch')
    out={k:ro(np.concatenate([z[k] for z in zs])) for k in ('f','s','r','rel','x','o','y','k','z','zk')}
    ct=np.array([len(z['o']) for z in zs],'i8');out.update(off=ro(np.r_[0,np.cumsum(ct)]),i=ro(np.repeat(np.arange(len(zs),dtype='i4'),ct)),ix=ro(np.arange(len(zs),dtype='i4')));return out

class HFTReceiver:
    def __init__(self,frontier):
        self.frontier=frontier;self.q=frontier.q;self.month=frontier.month;self.bank=Frozen(self.month);self.records=frontier.records;self.lane_map=frontier.lane_map;self.packets={};self.lanes={};self.gap=gaps(self.q)
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        m=self.records[j];f=int(m['fill']);ex=int(m['exit']);ready=int(m['ready']);b=int(m['book']);s=int(m['side']);q=self.q;valid=f+1<ex<ready and q['t'][ex]-q['t'][f]<=30000 and self.gap[ex]==self.gap[f]
        end=ex+1 if valid and b==0 else ready+1 if valid else f+1
        # Actual strict request is retained. Virtual reference offset is a retrospective
        # endpoint-comparator only, not an order, and never enters actual account cash.
        cmp_r=int(m['reference']) if b==0 and valid and m['reference_known'][0] else ex-f-1 if valid and b!=0 else -1
        if b==0 and cmp_r>0:assert cmp_r+f+1==ex
        # A virtual extremum is a retrospective comparator, not a causal close signal.
        r=cmp_r if b==0 else -1
        ff=np.array([f],'i4');ss=np.array([s],'i1');rr=np.array([r],'i4');zz={};micro={};contracts={}
        for loss in (False,True) if b==2 else (False,):
            z=V[loss].make(q[:end],ff,ss,rr,np.array([0],dtype='i4'),True);my,mk=M[loss].micro(q[:end],z)
            z=subset_events(z,ex-f-1 if valid else 0);n=len(z['o']);my,mk=my[:n],mk[:n];rows=np.arange(n,dtype='i8');cy,ck,ct=C3[loss].labels(q[:end],z,rows)
            zz[loss]=z;micro[loss]=(ro(my),ro(mk));contracts[loss]=(ro(cy),ro(ck),ro(ct))
        teach=np.zeros((1,6,15),'f4');cr=np.array([cmp_r],'i4');TEACH.teacher(ptr(q[:end]),end,ptr(ff),ptr(ss),ptr(cr),1,ptr(teach))
        if b==0 and not valid:assert not teach.any()
        p=dict(meta=m,book=b,side=s,ready=ready,end=end,valid=valid,comparator=cmp_r,signed=zz[False],objective=zz.get(True,zz[False]),micro=micro.get(True,micro[False]),signed_micro=micro[False],contracts=contracts.get(True,contracts[False]),signed_contracts=contracts[False],teacher=ro(teach),virtual_comparator=b!=0);self.packets[j]=p;return p
    def connect(self,number):
        if number not in (2,3):raise ValueError(number)
        lanes={};stats=Counter();bybook=Counter()
        for lane in self.lane_map:
            key=ast.literal_eval(lane['key']);ps=sorted([self.packet(j) for j in lane['paths']],key=lambda p:(p['meta']['fill'],p['meta']['identity']));b,s=lane['teacher'];assert all((p['book'],p['side'])==(b,s) for p in ps)
            if not ps:continue
            z=concatenate([p['signed'] for p in ps]);obj=concatenate([p['objective'] for p in ps]);loss=b==2
            my,mk=(ro(np.concatenate([p['micro'][k] for p in ps])) for k in (0,1));cy,ck,ct=(ro(np.concatenate([p['contracts'][k] for p in ps])) for k in range(3))
            if number==2:
                pred,short,req,diag=self.bank.two(self.q,z);forecast=(pred,short);known=int(obj['k'].sum()+mk.sum());interfaces=len(req)
            else:
                ctx,pred,ex,req,diag=self.bank.three(self.q,z);forecast=(ctx,pred,ex);known=int(ck.sum());interfaces=len(req)
            lanes[key]=dict(teacher=(b,s),paths=ps,signed=z,objective=obj,micro=(my,mk),contract=(cy,ck,ct),reference_forecast=forecast,reference_requests=req,reference_diagnostics=diag)
            stats.update(paths=len(ps),events=len(z['o']),known_labels=known,nonempty=int(len(z['o'])>0),policy_interfaces=interfaces,reference_requests=sum(len(v) for v in req.values()));bybook[b]+=known
        self.lanes[number]=lanes
        return dict(stats,recipient_origins=len(lanes),recipient_lanes=len({k[0] for k in lanes}),labels_by_book=dict(bybook),fit_called=False,authority_changed=False)
    def fit_arguments(self,number,key,frontier_ms,prior=None):
        """Strictly matured native observations; original fit functions are bound, not called.
        Original historical teacher/calibration still uses original prior-month source population."""
        lane=self.lanes[number][key];b,s=lane['teacher'];loss=b==2;ps=[p for p in lane['paths'] if self.q['t'][p['ready']]<frontier_ms];q=self.q[:np.searchsorted(self.q['t'],frontier_ms,side='left')]
        if not ps:return {}
        z=concatenate([p['objective'] for p in ps]);my,mk=(np.concatenate([p['micro'][k] for p in ps]) for k in (0,1));cy,ck,ct=(np.concatenate([p['contracts'][k] for p in ps]) for k in range(3))
        # Original grade is evaluated for each endpoint-specific bounded path. No global
        # Actual suffix or virtual comparator's fictitious delayed actual settlement.
        def grade(q0,g,f,s,r,lat):
            if not (len(f)==len(ps) and np.array_equal(f,z['f']) and np.array_equal(s,z['s']) and np.array_equal(r,z['r'])):raise ValueError('native reference identity mismatch')
            vals=[];known=[]
            for i,p in enumerate(ps):
                end=min(len(q0),p['end']);cmp=np.array([p['comparator']],'i4');vv,kk=R.grade(q0[:end],g[:end],f[i:i+1],s[i:i+1],cmp,lat)
                # A virtual comparator is an explicitly hypothetical preceding-quote
                # request evaluated at the original delays, not realized cash.
                if p['book']==0:kk[:]&=bool(p['meta']['reference_known'][R.LAT.index(lat)])
                vals.append((-vv if loss else vv)[0]);known.append(bool(kk[0]) and p['valid'])
            return np.array(vals,'i8'),np.array(known,bool)
        ref=SimpleNamespace(grade=grade,LAT=R.LAT);v=V[loss];m=M[loss];a=A3[loss];c=C3[loss];s3=S3[loss]
        # Source teacher original training ignores grade-known; restrict its source rows to
        # genuinely witnessed endpoints (no invalid/unknown comparator rows enter it).
        eligible=[p for p in ps if p['valid'] and p['comparator']>0];src=concatenate([dict(p['objective'],r=np.array([p['comparator']],'i4')) for p in eligible]) if eligible else H[loss].subset(z,np.empty(0,'i4'))
        def teacher_grade(q0,g,f,s,r,lat):
            if not np.array_equal(f,src['f']) or not np.array_equal(r,src['r']):raise ValueError('teacher identity mismatch')
            vv=[];kk=[]
            for i,p in enumerate(eligible):
                e=min(len(q0),p['end']);a0,b0=R.grade(q0[:e],g[:e],f[i:i+1],s[i:i+1],r[i:i+1],lat);vv.append((-a0 if loss else a0)[0]);kk.append(bool(b0[0]))
            assert all(kk), 'eligible source teacher endpoint unknown'
            return np.array(vv,'i8'),np.array(kk,bool)
        def labels(q0,z0,rows):
            if not np.array_equal(z0['f'],z['f']):raise ValueError('path identity mismatch')
            return cy[rows],ck[rows],ct[rows]
        if number==2:
            train=clone(v.train,R=SimpleNamespace(grade=teacher_grade,LAT=R.LAT));shortfit=m.shortfit
            return {'main':DeferredCall.bind(train,q,z,src,frontier_ms),'micro':DeferredCall.bind(shortfit,q,z,my,mk,frontier_ms)}
        train=clone(c.train,R=ref,labels=labels);B=SimpleNamespace(**vars(c));B.labels=labels;fitheads=clone(s3.fitheads,R=ref,B=B)
        # Exact original caller signature; a future authorized training driver supplies
        # the independently trained native book's prior HFT02 forecasts.
        tc,co,volcut=(self.bank.tc,self.bank.co,self.bank.volcut) if prior is None else prior
        role='frozen-reference-signature-only' if prior is None else 'caller-supplied-book-prior'
        return {'context':DeferredCall.bind(a.stats,q,z,tc,co,volcut,prior_role=role),'contracts':DeferredCall.bind(train,q,gaps(q),z,tc,volcut,frontier_ms,prior_role=role),'preserve':DeferredCall.bind(fitheads,q,gaps(q),z,tc,volcut,frontier_ms,prior_role=role)}
    def fit(self,*a,**k):raise PermissionError('Training disabled')
