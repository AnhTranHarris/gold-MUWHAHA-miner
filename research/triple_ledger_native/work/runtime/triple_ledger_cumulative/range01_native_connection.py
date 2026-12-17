"""Original RANGE01 target, frozen forecast, renewal, progression and matured memory receiver.
Protected execution remains untouched. Loss objective is not a signed source model.
"""
from collections import Counter
import ctypes as C,ast,hashlib,json
import numpy as np,joblib
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from h04_pretraining import W,original_defs
from hft02_03_connection import DeferredCall
from h06r_cycles123_connection import gaps
D=W/'original_range05/HFT_RANGE01';P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
A=21;TARGETS=np.array([0,25,50,75,100,150,200,300,500,700,1000,25,50,75,100,150,200,300,500,700,1000]);LAT=[0,250,1000]
R=original_defs(D/'run.py',('grade',),(),dict(np=np,LAT=LAT))
M=original_defs(D/'model.py',('design','ridge','pred','teacher','teachpred','fitmodel','forecasts','decide','pick'),('POL','TH'),dict(np=np,A=A,TARGETS=TARGETS,StandardScaler=StandardScaler,Ridge=Ridge))
# Original vectorized forecast assumed both sides and both volatility groups
# were populated. Independent specialist lanes may have empty groups; skip
# only those zero-row evaluations, preserving every nonempty prediction.
import inspect,textwrap
_fsrc=textwrap.dedent(inspect.getsource(M['forecasts']))
_fsrc=_fsrc.replace("i=np.flatnonzero((z['s']==s)&(z['anc'][:,j]>=0));x=", "i=np.flatnonzero((z['s']==s)&(z['anc'][:,j]>=0))\n   if not len(i):continue\n   x=")
_fsrc=_fsrc.replace("mask=(x[:,36]>=vol)==b;r[mask]=", "mask=(x[:,36]>=vol)==b\n     if not mask.any():continue\n     r[mask]=")
exec(compile(_fsrc,str(D/'model.py')+':empty-specialist-guard','exec'),M)
G=original_defs(D/'adapt.py',('groups','priorfit'),('NAMES',),dict(np=np,A=A))
T=original_defs(D/'progress.py',('states','fit','decide'),('ANCH',),dict(np=np,A=A,TARGETS=TARGETS,groups=G['groups']))
L=C.CDLL(str(D/'engine.so'));LL=C.CDLL(str(W/'range01_loss_objective.so'))
for lib in (L,LL):
    lib.requests.argtypes=[P,I,P,P,P,I,P,P];lib.requests.restype=None;lib.features.argtypes=[P,I,P,P,P,I,P];lib.features.restype=None
AD=C.CDLL(str(W/'range01_mature_adaptive.so'));AD.adaptive.argtypes=[P,P,P,P,P,P,P,I,P,P,I,C.c_double,P,P];AD.adaptive.restype=None

def packet(q,p,reference_exits,loss=False):
    r=p['record'];b,s,f,ex,ready=(int(r[k]) for k in ('book','side','fill','exit','ready'));end=(ex+1 if p['valid'] else f+1) if b==0 else ready+1;t=q[:end];g=gaps(t);ff=np.array([f],'i4');ss=np.array([s],'i1');rr=np.array([r['reference']],'i4');anc=np.full((1,2),-1,'i4');req=np.empty((1,2,A),'i4');x=np.zeros((1,2,82),'f4');lib=LL if loss else L
    lib.requests(ptr(t),len(t),ptr(ff),ptr(ss),ptr(rr),1,ptr(anc),ptr(req));lib.features(ptr(t),len(t),ptr(ff),ptr(ss),ptr(anc),1,ptr(x));y=np.zeros((1,2,A,3),'i4');k=np.zeros_like(y,bool)
    for j in range(2):
        if anc[0,j]<0:continue
        for a in range(A):
            v,ok,settle,_=R['grade'](t,g,ff,ss,req[:,j,a]);ok &= p['valid'];y[:,j,a]=v;k[:,j,a]=ok
        if b==0:
            # Strict parent must coincide with genuine observed settlement.
            pe=np.asarray(reference_exits.get(tuple(r['identity']),[-1]*3));base_ok=np.asarray(r['reference_known'])&(pe==ex)&(np.asarray(r['reference_cash'])==r['cash']);bv,bk,be,_=R['grade'](t,g,ff,ss,req[:,j,0]);base_ok &= bk[0] & (be[0]==ex) & (bv[0]==r['cash']);k[:,j]&=base_ok
    if loss:y=-y
    assert np.isfinite(x).all();return dict(f=ff,s=ss,anc=anc,req=req,x=x,y=y,k=k,ts=q['t'][ff],mat=np.array([q['t'][ready]],'i8'))

def merge(ps):return {k:np.ascontiguousarray(np.concatenate([p[k] for p in ps])) for k in ps[0]}

class Range01Receiver:
    def __init__(self,seq):
        self.seq=seq;self.q=seq.q;self.month=seq.month;self.cache={};self.lanes={};self.bank=None
        p=D/f'model_{self.month}.joblib'
        if p.exists():self.bank=joblib.load(p) # archive SHA verified at restore
        with np.load(D/f'prior_{self.month}.npz',allow_pickle=False) as z:self.prior,self.pn=(np.ascontiguousarray(z[k]) for k in ('prior','pn'));self.cut=float(z['cut'].item())
        self.progress=None
        p=D/f'progress_fit_{self.month}.npz'
        if p.exists():
            with np.load(p,allow_pickle=False) as z:self.progress=(float(z['cut']),{a:tuple(z[f'{a}_{j}'] for j in range(4)) for a in T['ANCH']})
    def connect(self):
        stats=Counter()
        for key,lane in self.seq.lanes.items():
            paths=sorted(lane['paths'],key=lambda p:(p['record']['fill'],p['record']['identity']));b,s=lane['teacher'];rows=[];objs=[]
            for p in paths:
                ident=tuple(p['record']['identity'])
                if ident not in self.cache:
                    signed=packet(self.q,p,self.seq.reference_exits);objective=packet(self.q,p,self.seq.reference_exits,True) if b==2 else signed
                    self.cache[ident]=(signed,objective)
                a,o=self.cache[ident];rows.append(a);objs.append(o)
            if not rows:continue
            z=merge(rows);o=merge(objs);n=len(z['f']);assert np.all(np.diff(z['ts'])>=0) and np.all(np.diff(z['mat'])>=0)
            requests={'strict':z['req'][:,0,0]};requests.update({f'fixed_{a}':z['req'][:,0,a] for a in range(1,A)})
            if self.bank:
                tc,models,gate=self.bank;pred=M['forecasts'](z,tc,models);requests['prior_fixed']=z['req'][:,0,int(gate['prior_fixed'])]
                for name in M['POL'][2:]:requests[name]=M['decide'](z,pred['ledger' if name=='renew' else name],gate[name],name=='renew')[0]
            gr=G['groups'](z,float(self.cut));dg=[]
            for mode,name in enumerate(G['NAMES'][1:]):
                ac=np.zeros(n,'i4');diag=np.zeros(6,'i8');y=np.ascontiguousarray(z['y'][:,0]);k=np.ascontiguousarray(z['k'][:,0],'u1');r=np.ascontiguousarray(z['req'][:,0]);AD.adaptive(ptr(z['ts']),ptr(z['mat']),ptr(z['s']),ptr(gr),ptr(y),ptr(k),ptr(r),n,ptr(self.prior),ptr(self.pn),mode,.025,ptr(ac),ptr(diag));requests[name]=r[np.arange(n),ac];dg.append(diag)
            if self.progress:
                cut,model=self.progress
                for name,src in [('progression',False),('ledger_progression',True)]:
                    act,stage=T['decide'](z,self.q,cut,model,src);requests[name]=z['req'][np.arange(n),0,act]
            self.lanes[key]=dict(teacher=(b,s),signed=z,objective=o,frozen_reference=requests,adaptive_diagnostics=dg)
            stats.update(paths=n,anchors=int((z['anc']>=0).sum()),known_signed=int(z['k'].sum()),known_objective=int(o['k'].sum()),frozen_requests=sum(len(v) for v in requests.values()),matured_memory_activations=sum(int(d[0]) for d in dg),policy_interfaces=len(requests))
        return dict(stats,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),fit_called=False,authority_changed=False,reference_only=True)
    def prior_arguments(self,key,cutoff_ms,volatility_cut):
        """Original adaptive prior from strictly matured independent recipient rows.
        No positive teacher or scaler fitting is substituted for missing book priors."""
        o=self.lanes[key]['objective'];u=(o['mat']<cutoff_ms)&(o['k'][:,0,0].all(1));z={k:v[u] for k,v in o.items()}
        if not u.any():return None
        return DeferredCall.bind(G['priorfit'],z,float(volatility_cut),prior_role='matured-book-specific-strict-reference-comparator')
