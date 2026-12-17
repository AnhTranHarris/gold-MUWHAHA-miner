"""Original H06R 1–3 specialist connection; no model fitting or order authority.
The source schedule is a frozen historical reference. Native book observations,
retrospective teachers and original frozen forecasts remain separate.
"""
from pathlib import Path
from types import SimpleNamespace, MappingProxyType
from collections import Counter
from inspect import signature
import ast, ctypes as C, json, hashlib
import numpy as np
from h04_pretraining import original_defs, W, ro, freeze
from h06r4c_pretraining import gaps, sha
# Reuse the exact 4H/4I endpoint functions without initializing unrelated
# live clock engines when reopening historical cycles.
_endpoint_defs=original_defs(W/'h06r4hi_connection.py',('endpoint','scalar'),(),dict(np=np))
endpoint,scalar=_endpoint_defs['endpoint'],_endpoint_defs['scalar']
D=next((W/'original_h06r_dependencies').glob('*CYCLE1*'))/'H06R'
E=next((W/'original_h06r_dependencies').glob('*CYCLE2*'))/'H06R2'
T=W/'original_h06r_cycle3'
CONFIGS=('R99 broad','R64 balanced','R61 broad','R120 volume broad')
S,F,Y,K,NA,INF,NHEAD=17,46,10,16,-1000000000,2147483647,14
P=C.c_void_p; ptr=lambda x:x.ctypes.data

def open_engine(name):
    lib=C.CDLL(str(W/name));lib.make.argtypes=[P,C.c_int];lib.make.restype=P
    lib.destroy.argtypes=[P];lib.destroy.restype=None
    lib.scan.argtypes=[P,P,P,P,C.c_int,P,P,P,P,P];lib.scan.restype=None
    return lib

def c1_defs(lib):
    return original_defs(D/'research.py',('scan','grade','basis','fit_sample','predict','req_early','req_runner','getreq','calibrate','timer'),('KINDS',),dict(np=np,lib=lib,ptr=ptr,S=S,F=F,Y=Y,NA=NA,INF=INF,NHEAD=NHEAD))
R=c1_defs(open_engine('h06r_cycle1_original.so'));L=c1_defs(open_engine('h06r_cycle1_loss_teacher.so'))
U=original_defs(E/'sequential.py',('utility','ridge','fit_groups','predict_groups','fit_policy','predict','direct','early','runner','select','calibration'),('KINDS',),dict(np=np,R=SimpleNamespace(**R),S=S,K=K,NA=NA,INF=INF))
context=C.CDLL(str(W/'h06r_cycle3_original.so'));context.context.argtypes=[P,P,P,C.c_int,P];context.context.restype=None
context.path.argtypes=[P,C.c_int,P,P,P,C.c_int,C.c_int,P];context.path.restype=None
context.equity.argtypes=[P,P,P,P,C.c_int,C.c_int,P];context.equity.restype=None
V=original_defs(T/'router.py',('basis','groups','realized','ridge','train','scores','choose','calibrate','score'),(),dict(np=np,R=SimpleNamespace(**R),lib=context,ptr=ptr))

def scan(q,f,s,r,loss=False):
    d=L if loss else R; lib=d['lib'];h=lib.make(ptr(q),len(q));assert h
    try:return tuple(ro(a) for a in d['scan'](h,f,s,r))
    finally:lib.destroy(h)

def features(q,f,s):
    f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');assert np.all(f>0)
    x=np.empty((len(f),32),'f4');context.context(ptr(q),ptr(f),ptr(s),len(f),ptr(x));return ro(x)

def bank(folder,month):
    m=f'models_{month}.npz';t=f'thresholds_{month}.json'
    receipt=json.loads((folder/f'completed_{month}.json').read_text())
    for p in (m,t):assert sha(folder/p)==receipt['files'][p],p
    with np.load(folder/m,allow_pickle=False) as z:co={k:ro(z[k]) for k in z.files}
    return co,json.loads((folder/t).read_text())

class FrozenCycles:
    def __init__(self,month):
        self.month=month;self.a,self.at=bank(D,month);self.b,self.bt=bank(E,month);self.c,self.ct=bank(T,month)
    def cycle1(self,d,r,config):
        r=np.asarray(r,'i4');c=CONFIGS[0] if config==CONFIGS[3] else config
        if self.month==1:return {},{k:ro(r.copy()) for k in ['reference',*R['KINDS'],'cooperative']}
        p={kind:ro(R['predict'](d,{i:self.a[f'{c}_{kind}_{i}'] for i in range(6)},kind)) for kind in ('tick','joint')}
        req={'reference':r};req.update({k:R['getreq'](r,d,p['tick' if k=='tick_early' else 'joint'],k,self.at[c][k]) for k in R['KINDS']})
        a,b=req['harvest'],req['survive'];early=np.minimum(np.where(a!=r,a,INF),np.where(b!=r,b,INF));run=np.where(req['expand']!=r,req['expand'],req['recover']);req['cooperative']=np.where(early!=INF,early,run).astype('i4')
        return p,{k:ro(v) for k,v in req.items()}
    def cycle2(self,d,r,config):
        r=np.asarray(r,'i4');c=CONFIGS[0] if config==CONFIGS[3] else config
        if self.month==1:return {},{k:ro(r.copy()) for k in ['reference',*U['KINDS']]}
        p={kind:ro(U['predict'](d,(self.b[f'{c}_{kind}_co'],self.b[f'{c}_{kind}_enabled']))) for kind in ('cash','risk')}
        req=U['select'](r,d,p['cash'],p['risk'],self.bt[c]);return p,{k:ro(v) for k,v in req.items()}
    def cycle3(self,q,f,s,x,one,two,config):
        names=['reference','q_harvest','q_survive','q_expand','q_recover','q_cash','q_risk']
        rs=[two[k] for k in names]
        if config!=CONFIGS[3]:names+=['harvest','tick_early'];rs += [one[k] for k in ('harvest','tick_early')]
        r=ro(np.ascontiguousarray(np.column_stack(rs),'i4'))
        if self.month==1:return names,r,{}, {k:ro(r[:,0].copy()) for k in ('nonlinear','hierarchical','cooperative')}
        p=V['scores'](q,f,s,x,self.c[f'{config}_co'],self.c[f'{config}_ctx'])
        return names,r,{k:ro(v) for k,v in p.items()},{k:ro(V['choose'](r,v,self.ct[config][k])[0]) for k,v in p.items()}

class SourceCycles:
    """Original frozen source route and original previous-month fit contracts."""
    def __init__(self,q,month):self.q=q;self.month=int(month);self.bank=FrozenCycles(month)
    def schedule(self,config):
        a=freeze.load_entries(self.month,config);f=np.asarray(a['fill_ordinal'],'i4');s=np.asarray(a['side'],'i1')
        assert np.array_equal(self.q['t'][f],a['fill_ms']) and np.array_equal(self.q['a'][f],a['fill_ask_cents']) and np.array_equal(self.q['b'][f],a['fill_bid_cents'])
        root=E if config==CONFIGS[3] else D
        with np.load(root/f'decisions_{self.month}.npz',allow_pickle=False) as z:r=z[config+'_reference'].astype('i4')
        return ro(f),ro(s),ro(r)
    def prior_fold(self,config,decision_month,cycle):
        if decision_month!=self.month+1 or decision_month>9:raise ValueError('requires original earlier month')
        q=self.q;f,s,r=self.schedule(config)
        if cycle in (1,2):
            if config==CONFIGS[3]:raise ValueError('original stress uses R99 models without refit')
            ix=np.sort(np.random.default_rng(67100+self.month+CONFIGS.index(config)*100).choice(len(f),min(10000,len(f)),False));f,s,r=f[ix],s[ix],r[ix]
            d=scan(q,f,s,r);days=q['t'][f]//86400000;ud=np.unique(days);split=ud[max(1,int(.65*len(ud)))];fit=q['t'][f]<split*86400000-30000
            if cycle==1:return {k:signature(R['fit_sample']).bind(d,days,split,k) for k in ('tick','joint')}
            return {k:signature(U['fit_policy']).bind(d,fit,days,k) for k in ('cash','risk')}
        if cycle!=3:raise ValueError('unknown cycle')
        x=features(q,f,s);days=q['t'][f]//86400000;ud=np.unique(days);split=ud[max(1,int(.65*len(ud)))];fit=q['t'][f]<split*86400000-30000
        with np.load(E/f'decisions_{self.month}.npz',allow_pickle=False) as z:rs=[z[config+'_'+k] for k in ('reference','q_harvest','q_survive','q_expand','q_recover','q_cash','q_risk')]
        if config!=CONFIGS[3]:
            with np.load(D/f'decisions_{self.month}.npz',allow_pickle=False) as z:rs += [z[config+'_'+k] for k in ('harvest','tick_early')]
        r=np.ascontiguousarray(np.column_stack(rs),'i4');vs,ks=V['realized'](q,gaps(q),f,s,r)
        return signature(V['train']).bind(q,f,s,x,r,days,fit,vs,ks)

class Cycle123Receiver:
    """Native own/incoming recipient bindings. Source-only frozen policy diagnostics.
    Native Actual never receives post-settlement labels; virtual retrospective
    teacher paths are separate from observed endpoint-bounded features.
    """
    def __init__(self,q,month,cutoff,records,lanes):
        self.q=q[:cutoff];self.month=int(month);self.cutoff=cutoff;self.records=records;self.lane_map=lanes;self.bank=FrozenCycles(month);self.packets={};self.lanes={}
        self.gap=gaps(self.q)
    @classmethod
    def from_saved(cls,q,root):
        root=Path(root);m=json.loads((root/'native_routes.json').read_text())
        with np.load(root/'native_arrays.npz',allow_pickle=False) as z:
            records=[dict(r,reference=int(z[f'{j}_data_r'][0]) if r['book']==0 and z[f'{j}_ref_known'][0] else -1,reference_known=np.asarray(z[f'{j}_ref_known'],bool),reference_cash=np.asarray(z[f'{j}_ref_cash'],'i8')) for j,r in enumerate(m['records'])]
        return cls(q,m['month'],m['cutoff'],records,m['lanes'])
    @classmethod
    def from_frontier(cls,parent,states,month):
        records=[];idx={}
        for p in parent.cache.values():
            if p is None:continue
            idx[p['identity']]=len(records);i,b,s=p['identity'];g=p['grades']['reference'];known=np.asarray(g['known'],bool).reshape(-1);cash=np.asarray(g['cash'],'i8').reshape(-1)
            records.append(dict(identity=list(p['identity']),book=b,side=s,fill=p['fill'],ready=p['ready'],exit=endpoint(p),cash=p['observed_signed_cash'],reference=scalar(p['requests']['reference']) if b==0 and known[0] else -1,reference_known=known,reference_cash=cash))
        lanes=[]
        for key,st in states.items():
            lane,origin=key;rows=parent.origin_rows(lane,origin,parent.cutoff);lanes.append(dict(key=repr(key),teacher=list(st.identity.teacher),paths=[idx[p['identity']] for p in rows if p['identity'] in idx]))
        return cls(parent.q,month,parent.cutoff,records,lanes)
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        m=self.records[j];q=self.q;f=int(m['fill']);b=int(m['book']);s=int(m['side']);ex=int(m['exit']);ready=int(m['ready']);assert f<ready<self.cutoff
        ff=np.array([f],'i4');ss=np.array([s],'i1');rr=np.array([m['reference'] if 0<m['reference']<32767 else -1],'i4')
        x=features(q[:f],ff,ss) # original context uses f-1, never the fill quote
        valid=f<ex<ready and q['t'][ex]-q['t'][f]<=30000 and self.gap[ex]==self.gap[f]
        if valid:
            mark=int(q['b'][ex])-int(q['a'][f])-2 if s==0 else int(q['b'][f])-int(q['a'][ex])-2;assert mark==m['cash']
        # Original 30s retrospective teacher is legal only for virtual books.
        # Actual scanner ends at its observed settlement; if absent, no path labels.
        end=ready+1 if b!=0 else (ex+1 if valid else f+1)
        observed_end=ex+1 if valid else f+1
        signed=scan(q[:end],ff,ss,rr)
        objective=scan(q[:end],ff,ss,rr,True) if b==2 else signed
        observed=scan(q[:observed_end],ff,ss,rr)
        # Native reference-delta target: exact observed/virtual endpoint cash;
        # virtual slot 16 is deliberately absent, not a synthetic order request.
        if valid and b!=0:
            y=objective[2].copy();ok=y[:,:,0]!=NA;v=-int(m['cash']) if b==2 else int(m['cash']);y[:,:,1]=np.where(ok,y[:,:,0]-v,NA);objective=(*objective[:2],ro(y),*objective[3:])
        # Use original signed frozen policies on native book input, diagnostic only.
        out={};horizon=q[:end];gg=gaps(horizon)
        for c in CONFIGS:
            p1,r1=self.bank.cycle1(signed,rr,c);p2,r2=self.bank.cycle2(signed,rr,c);names,r,p3,r3=self.bank.cycle3(q[:f],ff,ss,x,r1,r2,c)
            vs,ks=V['realized'](horizon,gg,ff,ss,r)
            # Native own reference is a distinct comparator, not a virtual execution.
            if b!=0 and valid:vs[:,:,0]=int(m['cash']);ks[:,:,0]=True
            elif b==0:
                for l in range(2):
                    if not (valid and m['reference_known'][l]):ks[l,0,0]=False;vs[l,0,0]=0
                    else:vs[l,0,0]=m['reference_cash'][l];ks[l,0,0]=True
            signed_values=ro(vs.copy());obj=ro(-vs if b==2 else vs.copy());out[c]=MappingProxyType(dict(names=tuple(names),requests=r,cycle1_forecasts=p1,cycle1_requests=r1,cycle2_forecasts=p2,cycle2_requests=r2,cycle3_scores=p3,cycle3_requests=r3,signed_values=signed_values,objective_values=obj,known=ro(ks)))
        p=MappingProxyType(dict(meta=m,context=x,observed=observed,signed_teacher=signed,objective_teacher=objective,policies=MappingProxyType(out),reference_only=True));self.packets[j]=p;return p
    def connect(self,cycle):
        """Attach one mechanism, retain earlier lanes; no fitting or synthetic support."""
        if cycle not in (1,2,3):raise ValueError('unknown cycle')
        stats=Counter();hist={}
        for lane in self.lane_map:
            key=ast.literal_eval(lane['key']);ps=[self.packet(j) for j in lane['paths']];ps.sort(key=lambda p:(p['meta']['fill'],p['meta']['identity']))
            if not ps:continue
            b,s=lane['teacher'];assert all([p['meta']['book'],p['meta']['side']]==[b,s] for p in ps)
            data=tuple(ro(np.concatenate([p['objective_teacher'][k] for p in ps])) for k in range(5));f=ro(np.array([p['meta']['fill'] for p in ps],'i4'));side=ro(np.full(len(ps),s,'i1'));days=ro(self.q['t'][f]//86400000);x=ro(np.concatenate([p['context'] for p in ps]));rts=tuple(p['meta']['ready'] for p in ps)
            hist[key]=MappingProxyType(dict(teacher=(b,s),packets=tuple(ps),data=data,fill=f,side=side,days=days,context=x,ready=rts));stats.update(paths=len(ps),nonempty=1,observed_landmarks=sum(int((p['observed'][1]>0).sum()) for p in ps))
            if cycle==1:stats.update(policy_interfaces=3*7,known_labels=int((data[2]!=NA).sum()),strict_rows=int(data[4].sum()),frozen_requests=sum(sum(len(v) for k,v in p['policies'][c]['cycle1_requests'].items() if k!='reference') for c in CONFIGS[:3] for p in ps))
            elif cycle==2:stats.update(policy_interfaces=4*7,strict_rows=int(((data[4]==1)&(data[2][:,:K,0]!=NA).all(1)).sum()),frozen_requests=sum(sum(len(v) for k,v in p['policies'][c]['cycle2_requests'].items() if k!='reference') for c in CONFIGS for p in ps))
            else:stats.update(policy_interfaces=4*3,known_labels=sum(int(p['policies'][c]['known'].sum()) for p in ps for c in CONFIGS),frozen_requests=sum(sum(len(v) for v in p['policies'][c]['cycle3_requests'].values()) for c in CONFIGS for p in ps),context_coordinates=len(ps)*32)
        self.lanes[cycle]=hist;return dict(stats,recipient_origins=len(hist),recipient_lanes=len({k[0] for k in hist}),cycle=cycle,fit_called=False,authority_changed=False)
    def fit_arguments(self,cycle,key,frontier_ms,config=CONFIGS[0]):
        """Expose only strictly matured recipient data to original learner signature.
        These are callable argument bindings; the caller must not fit before approval.
        """
        h=self.lanes[cycle][key];keep=np.array([self.q['t'][r]<frontier_ms for r in h['ready']],bool)
        ix=np.flatnonzero(keep);d=tuple(ro(a[ix]) for a in h['data']);days=h['days'][ix];split=int(frontier_ms//86400000)
        if cycle==1:return {k:signature(R['fit_sample']).bind(d,days,split,k) for k in ('tick','joint')}
        if cycle==2:
            f=h['fill'][ix];fit=self.q['t'][f]<frontier_ms-30000
            return {k:signature(U['fit_policy']).bind(d,fit,days,k) for k in ('cash','risk')}
        if config not in CONFIGS:raise ValueError('source config')
        ps=[h['packets'][i] for i in ix];f=h['fill'][ix];s=h['side'][ix];x=h['context'][ix];n=7 if config==CONFIGS[3] else 9
        r=np.concatenate([p['policies'][config]['requests'] for p in ps]) if ps else np.empty((0,n),'i4')
        vs=np.concatenate([p['policies'][config]['objective_values'] for p in ps],axis=1) if ps else np.empty((2,0,n),'i8');ks=np.concatenate([p['policies'][config]['known'] for p in ps],axis=1) if ps else np.empty((2,0,n),bool)
        fit=self.q['t'][f]<frontier_ms-30000
        prefix=int(np.searchsorted(self.q['t'],frontier_ms,side='left'))
        return signature(V['train']).bind(self.q[:prefix],f,s,x,r,days,fit,vs,ks)
    def fit(self,*a,**k):raise PermissionError('Training disabled for current assembly stage')
