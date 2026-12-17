"""LN14_R1: explicitly authorized reconstruction, NOT the unrecovered LN14 code.
Uses original recovered LN13 112-coordinate scanner; no active trading authority.
Native labels come only from the ordinary admission journal. Archived R9 leg
labels are a separate auxiliary reference domain, never native book identities.
Every fitting entry point is explicitly gated; publication never fits a model.
"""
from __future__ import annotations
from pathlib import Path
from dataclasses import dataclass
import ctypes as C
import json, tempfile, subprocess, shutil
import numpy as np

ROOT = Path(__file__).resolve().parent
QT = np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
SIDES = tuple((b,s) for b in range(3) for s in range(2))
LANES = tuple((*r,*t) for r in SIDES for t in [r,*[z for z in SIDES if z[0]!=r[0]]])
HORIZONS = (5000,15000,30000,60000)
COLS = tuple(np.r_[np.arange(i*8,i*8+8),np.arange(32+i*14,32+i*14+14),np.arange(88+i*6,88+i*6+6)] for i in range(4))
# New R1 configurations, not purported original names/settings. Four individual
# specialists and 13 cooperative alternatives retain the five recovered families.
VARIANTS = {f'expert_{n}':('expert',(i,)) for i,n in enumerate(('s5','s15','s30','m1'))}
for family in ('mixture','geometric','neural'):
    for name,ix in [('all',(0,1,2,3)),('fast',(0,1,2)),('context',(1,2,3))]:
        VARIANTS[f'{family}_{name}']=(family,ix)
VARIANTS.update(role_gate=('role_gate',(0,1,2,3)),role_neural=('role_neural',(0,1,2,3)),recursive_fast=('recursive_fast',(0,1,2,3)),recursive_multi=('recursive_multi',(0,1,2,3)))
assert len(VARIANTS)==17
PARAMS=dict(objective='binary',learning_rate=.13,num_leaves=19,min_data_in_leaf=150,max_bin=31,num_threads=4,verbosity=-1,seed=2667,force_col_wise=True,feature_fraction=.75,deterministic=True)


def clock_geometry(q,cutoff):
    """LN15-derived group clock (new LN14_R1 transport choice), original LN13 math.
    All same-ms revisions consumed before a decision. Next strictly later quote
    supplies the modeled fill. No future price is a feature.
    """
    q=np.asarray(q)
    if q.dtype!=QT or not q.flags.c_contiguous or not 1<cutoff<=len(q):raise ValueError('quote domain')
    t=q['t'][:cutoff]
    if np.any(np.diff(t)<0):raise ValueError('quote order')
    ends=np.flatnonzero(t[1:]!=t[:-1]).astype('i8')
    bucket=t[ends]//250
    ids=np.ascontiguousarray(ends[np.r_[True,bucket[1:]!=bucket[:-1]]]) if len(ends) else np.empty(0,'i8')
    ids=np.ascontiguousarray(ids[t[ids+1]<t[-1]])
    x=np.empty((len(ids),112),'f4')
    if len(ids):
        with tempfile.TemporaryDirectory(prefix='ln14_r1_') as td:
            so=Path(td)/'geometry.so'
            subprocess.run(['g++','-std=c++17','-O2','-shared','-fPIC',str(ROOT/'recovered_ln13/transport.cpp'),'-o',str(so)],check=True,capture_output=True)
            lib=C.CDLL(str(so));fn=lib.ln13_geometry_read
            fn.argtypes=[C.c_void_p,C.c_int64,C.c_void_p,C.c_int64,C.c_void_p];fn.restype=C.c_int
            rc=fn(q.ctypes.data,cutoff,ids.ctypes.data,len(ids),x.ctypes.data)
            if rc or not np.isfinite(x).all():raise ValueError(f'geometry transport {rc}')
    return ids,t[ids],t[ids+1],x


def role_reference(archive,month,q,t,f,cutoff_ms):
    """Use genuine R9 leg labels only in an explicitly separate auxiliary bank."""
    from ln27_28_competing_learning import source_reference,side_hit
    ref,leg,pin=source_reference(archive,month)
    role=np.full((len(t),2),-1,'i1');ready=np.full((len(t),2),-1,'i8')
    for s,sign in enumerate((1,-1)):
        hit,j=side_hit(f,ref,sign)
        ii=np.flatnonzero(hit)
        rr=ref[j[ii]];l=leg[j[ii]]
        valid=(rr[:,1]>=1)&(rr[:,1]<=len(q))&(l>=1)&(rr[:,3]<cutoff_ms)
        idx=ii[valid];r=rr[valid];l=l[valid]
        # The archived R9 entry_quote_ordinal is one-based.
        valid=q['t'][r[:,1]-1]==r[:,2]
        idx=idx[valid];r=r[valid];l=l[valid]
        mature=np.maximum(f[idx]+1000,r[:,3]);z=np.searchsorted(q['t'],mature,'right');valid=z<len(q)
        idx=idx[valid];z=z[valid];l=l[valid];valid=q['t'][z]<cutoff_ms
        role[idx[valid],s]=(l[valid]>1).astype('i1');ready[idx[valid],s]=q['t'][z[valid]]
    return role,ready,pin


def capture(journal,month,source_tape,cutoff,*,role_archive=None):
    q=journal.q;ids,t,f,x=clock_geometry(q,cutoff);front=int(q['t'][cutoff-1]);arrays=dict(ordinal=ids,decision_ms=t,fill_ms=f,geometry=x)
    summary={}
    for b in range(3):
        y,_,known,ready=journal.labels(b,t,f)
        known &= (ready>=0)&(ready<front)
        arrays[f'book{b}_label']=np.where(known,y,-1).astype('i1');arrays[f'book{b}_ready']=np.where(known,ready,-1).astype('i8')
        ref=journal.references(b);arrays[f'book{b}_refs']=ref[ref[:,5]<front]
        summary[str(b)]={'positive':int((known&y).sum()),'negative':int((known&~y).sum()),'unknown':int((~known).sum())}
    role=np.full((len(t),2),-1,'i1');ready=np.full((len(t),2),-1,'i8');pin=None
    if role_archive is not None:
        role,ready,pin=role_reference(role_archive,month,q[:cutoff],t,f,front)
    arrays.update(reference_role=role,reference_role_ready=ready)
    complete=Path(source_tape).stat().st_size//16==len(q) and cutoff==len(q)-1
    proof=dict(schema='LN14_R1',month=month,quotes=len(q),cutoff=cutoff,frontier_ms=front,complete_month=complete,source_tape=str(source_tape),source_role_archive_sha256=pin,source_role_rows=int((role>=0).sum()),native_role_positive_available=False,book_counts=summary,candidate_rows=len(t),recipient_lanes=len(LANES),variant_count=len(VARIANTS),fit_called=False,authority_changed=False,original_equivalence=False)
    return arrays,proof


def publish(journal,month,source_tape,cutoff,destination,*,role_archive=None):
    a,p=capture(journal,month,source_tape,cutoff,role_archive=role_archive)
    np.savez_compressed(destination,proof=json.dumps(p),**a)
    return p

@dataclass
class Month:
    arrays:dict
    proof:dict
    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as z:
            p=json.loads(str(z['proof']));a={k:z[k] for k in z.files if k!='proof'}
        if p['schema']!='LN14_R1' or p['fit_called'] or p['authority_changed']:raise ValueError('wrong history')
        n=len(a['decision_ms']);t=a['decision_ms'];f=a['fill_ms']
        if a['geometry'].shape!=(n,112) or not np.isfinite(a['geometry']).all() or np.any(t>=f) or np.any(np.diff(t)<=0) or np.any(f>=p['frontier_ms']):raise ValueError('invalid candidate clock')
        for name,rr in [(f'book{b}_label',f'book{b}_ready') for b in range(3)]+[('reference_role','reference_role_ready')]:
            y=a[name];r=a[rr]
            if y.shape!=(n,2) or r.shape!=y.shape or not np.isin(y,[-1,0,1]).all() or np.any((y<0)!=(r<0)) or np.any(r>=p['frontier_ms']) or np.any((y>=0)&(r<f[:,None])):raise ValueError('label maturity')
        return cls(a,p)


def lane_data(m,key):
    if key not in LANES:raise ValueError('invalid recipient origin')
    b,s=key[2:];a=m.arrays
    return a['geometry'],a[f'book{b}_label'][:,s],a[f'book{b}_ready'][:,s],a['reference_role'][:,s],a['reference_role_ready'][:,s]


def fit_plan(months,key,*,diagnostic=False):
    """Only original-lineage Jan-Apr development folds; no fitting here."""
    months=list(months);numbers=[m.proof['month'] for m in months]
    if not months or numbers!=sorted(set(numbers)) or any(m not in (1,2,3,4) for m in numbers):raise ValueError('development fold months')
    if not diagnostic and (numbers!=[1,2,3,4] or not all(m.proof['complete_month'] for m in months)):raise ValueError('complete development months required')
    if any(a.proof['frontier_ms']>=b.arrays['decision_ms'][0] for a,b in zip(months,months[1:])):raise ValueError('overlap')
    counts=[]
    for m in months:
        _,y,_,r,_=lane_data(m,key);counts.append(dict(month=m.proof['month'],known=int((y>=0).sum()),positive=int((y==1).sum()),negative=int((y==0).sum()),reference_first=int((r==0).sum()),reference_subsequent=int((r==1).sum())))
    return dict(lane=key,counts=counts,expert_dimensions=[len(c) for c in COLS],variants=list(VARIANTS),folds=[{'fit':[1,2],'predict':3},{'fit':[1,2,3],'predict':4}],fit_called=False,diagnostic=diagnostic,fit_callable=fit_bank)


def _logit(p):
    p=np.clip(np.asarray(p,'f4'),1e-6,1-1e-6);return np.log(p)-np.log1p(-p)


def causal_memory(t,p,state=None):
    """Previous-only evidence with elapsed-time decay; no outcome/teacher input.
    R1 uses the four recovered horizon constants and 120s original geometry gap.
    The state is lane-owned and may be carried between scoring chunks.
    """
    t=np.asarray(t,'i8');p=np.asarray(p,'f4')
    if p.shape!=(len(t),4) or not np.isfinite(p).all() or np.any((p<0)|(p>1)) or np.any(np.diff(t)<=0):raise ValueError('recursive input')
    last,mem=(None,np.zeros((4,4),'f4')) if state is None else (int(state[0]),np.array(state[1],'f4',copy=True))
    if mem.shape!=(4,4) or not np.isfinite(mem).all():raise ValueError('recursive state')
    out=np.empty((len(t),16),'f4');l=_logit(p)
    for i,now in enumerate(t):
        if last is None or now-last>120000:mem.fill(0);decay=np.zeros((4,1),'f4')
        else:
            if now<=last:raise ValueError('recursive state clock')
            decay=np.exp(-(now-last)/np.asarray(HORIZONS,'f4'))[:,None];mem*=decay
        out[i]=mem.reshape(-1) # state prior to current expert evidence
        mem+=(1-decay)*l[i][None,:];last=int(now)
    return out,None if last is None else (last,mem)


def design(name,x,p,role,memory):
    family,ix=VARIANTS[name];p=p[:,ix];l=_logit(p)
    if family=='expert':return l
    if family in ('mixture','geometric'):return np.c_[x,l].astype('f4')
    if family=='neural':return np.c_[x,l].astype('f4')
    if family in ('role_gate','role_neural'):return np.c_[x,l,_logit(role)].astype('f4')
    n=8 if family=='recursive_fast' else 16
    return np.c_[x,l,memory[:,:n]].astype('f4')


def _sigmoid(x):return 1/(1+np.exp(-np.clip(x,-80,80)))

def _forward(name,z,p,weights):
    family,ix=VARIANTS[name];p=p[:,ix]
    if family=='expert':return p[:,0]
    z=(z-weights['mu'])/weights['sd'];h=z@weights['w0'].T+weights['b0'];h=h*_sigmoid(h);v=h@weights['w1'].T+weights['b1']
    if family in ('mixture','geometric','role_gate'):
        a=np.exp(v-v.max(axis=1,keepdims=True));a/=a.sum(1,keepdims=True)
        if family=='geometric':return _sigmoid((a*_logit(p)).sum(1))
        return (a*p).sum(1)
    return _sigmoid(v[:,0])


def _fit_experts(months,key):
    import lightgbm as lgb
    x=[];y=[];rx=[];ry=[]
    for m in months:
        a,b,_,r,_=lane_data(m,key);k=b>=0;rk=r>=0;x.append(a[k]);y.append(b[k]);rx.append(a[rk]);ry.append(r[rk])
    x=np.concatenate(x);y=np.concatenate(y);rx=np.concatenate(rx);ry=np.concatenate(ry)
    if set(np.unique(y))!={0,1} or set(np.unique(ry))!={0,1}:raise ValueError('native or source-role class support absent')
    # Full eligible populations; new reconstruction rather than invented original LN14 sampling.
    models=[lgb.train(PARAMS,lgb.Dataset(x[:,ix],label=y),num_boost_round=12) for ix in COLS]
    role=lgb.train(PARAMS,lgb.Dataset(rx,label=ry),num_boost_round=12)
    return models,role


def _pred(models,role,x):
    return np.column_stack([m.predict(x[:,ix],num_threads=4) for m,ix in zip(models,COLS)]).astype('f4'),role.predict(x,num_threads=4).astype('f4')


def _fit_fusion(name,x,p,y):
    import torch
    torch.set_num_threads(4);torch.manual_seed(20261126)
    family,ix=VARIANTS[name];gate=family in ('mixture','geometric','role_gate')
    mu=x.mean(0);sd=x.std(0).clip(.01);z=torch.from_numpy(((x-mu)/sd).astype('f4'));q=torch.from_numpy(p[:,ix].copy());Y=torch.from_numpy(y.astype('f4'))
    net=torch.nn.Sequential(torch.nn.Linear(z.shape[1],24),torch.nn.SiLU(),torch.nn.Linear(24,len(ix) if gate else 1));opt=torch.optim.AdamW(net.parameters(),lr=.006,weight_decay=.01)
    for _ in range(10):
        for ids in torch.randperm(len(Y)).split(4096):
            v=net(z[ids]);a=torch.softmax(v,1) if gate else None
            if family=='geometric':pred=torch.sigmoid((a*torch.logit(q[ids].clamp(1e-6,1-1e-6))).sum(1))
            elif gate:pred=(a*q[ids]).sum(1)
            else:pred=torch.sigmoid(v[:,0])
            loss=torch.nn.functional.binary_cross_entropy(pred.clamp(1e-6,1-1e-6),Y[ids]);opt.zero_grad();loss.backward();opt.step()
    return dict(mu=mu,sd=sd,w0=net[0].weight.detach().numpy(),b0=net[0].bias.detach().numpy(),w1=net[2].weight.detach().numpy(),b1=net[2].bias.detach().numpy())


def fit_bank(months,key,destination,*,training_authorized=False):
    """Future authorized training only. No fit on incomplete or diagnostic history.
    Fits a new isolated bank; does not mutate protected sources, other lanes or authority.
    """
    if training_authorized is not True:raise PermissionError('LN14_R1 training not authorized')
    months=list(months);fit_plan(months,key)
    dest=Path(destination)
    if dest.exists():raise FileExistsError(dest)
    blocks=[]
    for n in (2,3):
        models,role=_fit_experts(months[:n],key);m=months[n];x,y,_,_,_=lane_data(m,key);p,r=_pred(models,role,x);mem,_=causal_memory(m.arrays['decision_ms'],p);k=y>=0
        blocks.append((x[k],p[k],r[k],mem[k],y[k]))
    x,p,r,mem,y=(np.concatenate([z[i] for z in blocks]) for i in range(5))
    if set(np.unique(y))!={0,1}:raise ValueError('forward-fold native support absent')
    models,role=_fit_experts(months,key)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='ln14_bank_') as td:
        tmp=Path(td)/'bank';tmp.mkdir()
        for i,m in enumerate(models):m.save_model(str(tmp/f'expert{i}.lgb'))
        role.save_model(str(tmp/'reference_role.lgb'))
        for name,(family,_) in VARIANTS.items():
            if family!='expert':np.savez(tmp/f'{name}.npz',**_fit_fusion(name,design(name,x,p,r,mem),p,y))
        (tmp/'metadata.json').write_text(json.dumps(dict(schema='LN14_R1',lane=key,fit_through_ms=months[-1].proof['frontier_ms'],fit_months=[1,2,3,4],role_domain='archived original R9 role auxiliary, not native identities',oof_rows=len(y),original_equivalence=False,authority_changed=False)))
        tmp.rename(dest)
    return dest


class Scorer:
    def __init__(self,path,key):
        import lightgbm as lgb
        path=Path(path);self.meta=json.loads((path/'metadata.json').read_text())
        if self.meta['schema']!='LN14_R1' or tuple(self.meta['lane'])!=key or self.meta['authority_changed']:raise ValueError('bank identity')
        self.experts=[lgb.Booster(model_file=str(path/f'expert{i}.lgb')) for i in range(4)];self.role=lgb.Booster(model_file=str(path/'reference_role.lgb'));self.weights={}
        for name,(family,_) in VARIANTS.items():
            if family!='expert':
                with np.load(path/f'{name}.npz',allow_pickle=False) as z:self.weights[name]=dict(z)
        self.state=None
    def score(self,x,t):
        x=np.asarray(x,'f4');t=np.asarray(t,'i8')
        if x.shape!=(len(t),112) or not np.isfinite(x).all() or np.any(t<=self.meta['fit_through_ms']):raise ValueError('score domain')
        p,r=_pred(self.experts,self.role,x);mem,self.state=causal_memory(t,p,self.state)
        return {name:_forward(name,design(name,x,p,r,mem),p,self.weights.get(name)) for name in VARIANTS}


def calibration_arguments(month,key,scorer,*,calibration_authorized=False):
    """Deferred May policy calibration, never mutates live trading authority."""
    if calibration_authorized is not True:raise PermissionError('calibration not authorized')
    if month.proof['month']!=5 or not month.proof['complete_month'] or tuple(scorer.meta['lane'])!=key:raise ValueError('complete matching May bank required')
    a=month.arrays;b,s=key[2:];target=a[f'book{b}_refs'];target=target[target[:,4]==(1 if s==0 else -1),2]
    return dict(fill_ms=a['fill_ms'],decision_ms=a['decision_ms'],scores=scorer.score(a['geometry'],a['decision_ms']),reference_times=target,match_tolerance_ms=1000,authority_changed=False)


def committed_plans(output_dir):
    """Read only committed Jan-Apr history, never diagnostic or pending files."""
    root=Path(output_dir)/'ln14_r1_native_history'
    months=[Month.load(root/f'month{i:02}.npz') for i in range(1,5)]
    return [(k,fit_plan(months,k),months) for k in LANES]


class RecipientScorer:
    """Future fitted cooperative delivery: one own bank and four peer banks.
    Each retains its independently learned prediction semantics and memory.
    Return evidence to the named receiving specialist, never an order or veto.
    """
    def __init__(self,recipient,bank_paths):
        recipient=tuple(recipient)
        if recipient not in SIDES:raise ValueError('recipient')
        keys=tuple(k for k in LANES if k[:2]==recipient)
        if set(bank_paths)!=set(keys):raise ValueError('complete own/peer bank set required')
        self.recipient=recipient;self.banks={k:Scorer(bank_paths[k],k) for k in keys}
    def evidence(self,x,t):
        return {k[2:]:dict(recipient=self.recipient,teacher=k[2:],scores=s.score(x,t),authority_changed=False) for k,s in self.banks.items()}


def paired_policy_arguments(buy,sell,targets):
    """Source-native paired grader callable, held for authorized calibration.
    Both score bundles must come from matching independent frozen prior-fit
    banks on the same May candidates. No threshold selection or fit here.
    """
    from ln_fusion_connection import extract
    import numba as nb
    t=np.asarray(buy['fill_ms'],'i8')
    if not np.array_equal(t,sell['fill_ms']) or not np.array_equal(buy['decision_ms'],sell['decision_ms']):raise ValueError('paired candidate domain')
    if set(buy['scores'])!=set(VARIANTS) or set(sell['scores'])!=set(VARIANTS):raise ValueError('variant bank mismatch')
    targets=np.asarray(targets,'i8')
    if targets.ndim!=2 or targets.shape[1]!=5 or np.any(np.diff(targets[:,2])<0):raise ValueError('target ledger')
    g=extract(ROOT/'original_ln/original/LN15_LN16/grade_base.py',{'emit','match','evalp'},dict(np=np,nb=nb))
    return {v:dict(grader=g['evalp'],args=(t,np.column_stack([buy['scores'][v],sell['scores'][v]]),targets),thresholds_deferred=True,authority_changed=False) for v in VARIANTS}
