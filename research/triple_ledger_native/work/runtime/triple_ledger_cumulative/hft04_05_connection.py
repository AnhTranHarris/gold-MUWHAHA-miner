"""HFT04/05 exact original deadline and first-passage research families.
Native recipient labels are independently endpoint bounded; frozen requests
remain reference-only. New fitting is never invoked by this module."""
from hft02_03_connection import *
import heapq
from collections import deque
B4=D/'HFT04';B5=D/'HFT05'
VARIANTS={'base':B4,'early':B4/'early','window':B4/'window'}
U={};F5={};G5={}

def full_pin(folder,name):
    p=folder/name;root=D/p.relative_to(D).parts[0];rel=str(p.relative_to(D));pins={n.strip():h for h,n in (line.split(maxsplit=1) for line in (root/'SHA256SUMS').read_text().splitlines() if line.strip())}
    assert sha(p)==pins[rel],rel
    if name.endswith('.json'):return json.loads(p.read_text())
    with np.load(p,allow_pickle=False) as a:return {k:ro(a[k]) for k in a.files}

for loss in (False,True):
    for variant,folder in VARIANTS.items():
        l=lib(W/f'hft04_{variant}_{"loss" if loss else "original"}.so',{'labels':[P,I,P,P,P]+([P] if variant!='base' else [])+[I]+[P]*5,'replay':[P,I,P,P,P,I]+[P]*5+[I]+[P]*9})
        # Keep the exact teacher, basis, fit and calibrated inference functions.
        # The original historical teacher population is still a separate source contract.
        U[loss,variant]=namespace(folder/'run04.py',('basis','get','labels','teacher','teachpred','design','fitmodel','pred','replay','strictgrade','applycal'),('NA','LAT','DUR','F','BOUND'),L=l,H=H[loss],V=V[loss],R=R)
    e=lib(W/f'hft05_timer_{"loss" if loss else "original"}.so',{'label':[P,I,P,P,I]+[P]*11,'replay':[P,I]+[P]*17+[I]+[P]*4})
    F5[loss]=namespace(B5/'run05.py',('prepare','design','fit','predict','table','replay','scores'),('A','LAT','CUT'),H=H[loss],U=U[loss,'window'],V=V[loss],R=R,E=e)
    G5[loss]=namespace(B5/'refine05.py',('proposal','key','train_table','posterior','simulate'),('TH','W'),U=F5[loss],V=V[loss],R=R,A=8,heapq=heapq,deque=deque)
TIMER=namespace(B4/'window/deadline.py',('timer',),())

def oriented_teacher(fn, path, variable, loss, **updates):
    """Reuse the original teacher body; only mirror its executable cash target."""
    if not loss:return clone(fn,**updates)
    node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==fn.__name__)
    matches=[n for n in ast.walk(node) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==variable]
    assert len(matches)==1
    matches[0].value=ast.UnaryOp(op=ast.USub(),operand=matches[0].value)
    env=dict(fn.__globals__);env.update(updates);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(path),'exec'),env);return env[fn.__name__]

class Frozen45:
    def __init__(self,m):
        self.b4={}
        for v,f in VARIANTS.items():
            a=full_pin(f,f'model_{m}.npz');t={g:a[f't{g}'] for g in range(4)};co={g:tuple(a[f'm{g}_{j}'] for j in range(2)) for g in range(4)};self.b4[v]=(t,co,a['tab'],full_pin(f,f'gate_{m}.json'))
        a=full_pin(B5,f'model_{m}.npz');self.c5=a['co'];self.cal=a['cal'];self.g5=full_pin(B5,f'gate_{m}.json');self.tabs=full_pin(B5,f'proposal_model_{m}.npz')['tabs'];self.pg5=full_pin(B5,f'proposal_gate_{m}.json')
    def four(self,q,v,z,lab):
        a=U[False,v];t,co,tab,gate=self.b4[v];p=a.applycal(z,a.pred(z,t,co),tab);return p,{name:a.replay(q,z,lab,p,gate[str(i)],i) for i,name in enumerate(('cash','teacher','actual','dual'))}
    def five(self,q,z):
        a=F5[False];b=G5[False];tc=self.b4['window'][0];p=a.predict(q,z,tc,self.c5);out={name:a.replay(q,z,p,self.g5[str(i)],self.cal,i) for i,name in enumerate(('direct','selected_cal','actual','dual'))}
        for i,name in enumerate(('first_passage','actual_cal','dual_cal')):
            k,g=self.pg5[str(i)];out[name]=b.simulate(q,z,p,self.tabs[k],b.TH[k],g,i)
        return p,out

def aggregate4(ps,variant,kind):
    zs=[p['four'][variant][kind][0] for p in ps];labs=[p['four'][variant][kind][1] for p in ps];keys=('f','s','original','r','ax','first','valid','group','trend','bin')+(() if variant=='base' else ('ref',));z={k:ro(np.concatenate([a[k] for a in zs])) for k in keys};return z,tuple(ro(np.concatenate([lb[i] for lb in labs])) for i in range(5))

def aggregate5(ps,kind):
    zs=[p['five'][kind] for p in ps];z={k:ro(np.concatenate([a[k] for a in zs])) for k in zs[0] if k not in ('off','i','ix')};cts=np.array([len(a['x']) for a in zs],'i4');z['off']=ro(np.r_[0,np.cumsum(cts)].astype('i4'));z['i']=ro(np.repeat(np.arange(len(ps),dtype='i4'),cts));z['ix']=ro(np.arange(len(ps),dtype='i4'));return z

class HFT45Receiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.bank=Frozen45(parent.month);self.packets={};self.lanes={}
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        p=self.parent.packet(j);m=p['meta'];b=p['book'];s=p['side'];q=self.q[:p['end']];f=np.array([m['fill']],'i4');side=np.array([s],'i1');r=p['signed']['r'];ix=np.array([0],'i4');out=dict(meta=m,book=b,side=s,ready=p['ready'],end=p['end'],comparator=p['comparator'],valid=p['valid'],four={v:{} for v in VARIANTS},five={},timer={})
        for kind in (False,True) if b==2 else (False,):
            for variant in VARIANTS:
                a=U[kind,variant];z=a.get(q,f,side,r,ix);lab=a.labels(q,z);out['four'][variant][kind]=(z,lab)
            a=F5[kind];out['five'][kind]=a.prepare(q,f,side,r,ix)
        for v in VARIANTS:out['four'][v]['objective']=out['four'][v].get(True,out['four'][v][False]);out['four'][v]['signed']=out['four'][v][False]
        out['five']['signed']=out['five'][False];out['five']['objective']=out['five'].get(True,out['five'][False])
        for ms in (24500,26000,26500,27000,28000):
            out['timer'][ms]=tuple(TIMER.timer(q,gaps(q),f,side,r,ms,lat) for lat in (0,250,1000))
        self.packets[j]=out;return out
    def connect(self,number):
        assert number in (4,5);lanes={};stats=Counter();bybook=Counter()
        for l in self.parent.lane_map:
            key=ast.literal_eval(l['key']);ps=sorted([self.packet(j) for j in l['paths']],key=lambda p:(p['meta']['fill'],p['meta']['identity']));b,s=l['teacher'];assert all((p['book'],p['side'])==(b,s) for p in ps)
            if not ps:continue
            h=dict(paths=ps,teacher=(b,s));known=0;reqs=0;interfaces=0;events=0
            if number==4:
                h['variants']={}
                for v in VARIANTS:
                    z,lab=aggregate4(ps,v,'signed');obj,ol=aggregate4(ps,v,'objective');pred,requests=self.bank.four(self.q,v,z,lab);h['variants'][v]=dict(signed=z,signed_labels=lab,objective=obj,labels=ol,reference_forecast=pred,reference_requests=requests);known+=int(ol[3].sum());events+=int(obj['valid'].sum());reqs+=sum(len(r[0]) for r in requests.values());interfaces+=len(requests)
                # The original deadline sampler is reference-only; objective sign separate.
                h['timer']=tuple(p['timer'] for p in ps);interfaces+=15;reqs+=len(ps)*15
            else:
                z=aggregate5(ps,'signed');obj=aggregate5(ps,'objective');pred,requests=self.bank.five(self.q,z);h.update(signed=z,objective=obj,reference_forecast=pred,reference_requests=requests);known=int(obj['k'].sum());events=len(obj['ord']);interfaces=len(requests);reqs=sum(len(v[0]) for v in requests.values())
            lanes[key]=h;stats.update(paths=len(ps),events=events,known_labels=known,nonempty=int(events>0),policy_interfaces=interfaces,reference_requests=reqs);bybook[b]+=known
        self.lanes[number]=lanes;return dict(stats,recipient_origins=len(lanes),recipient_lanes=len({k[0] for k in lanes}),labels_by_book=dict(bybook),fit_called=False,authority_changed=False)
    def fit_arguments(self,number,key,frontier_ms,prior=None):
        h=self.lanes[number][key];b,s=h['teacher'];loss=b==2;ps=[p for p in h['paths'] if self.q['t'][p['ready']]<frontier_ms];q=self.q[:np.searchsorted(self.q['t'],frontier_ms,side='left')];out={}
        if not ps:return out
        role='frozen-reference-signature-only' if prior is None else 'caller-supplied-book-prior'
        if number==4:
            for variant in VARIANTS:
                a=U[loss,variant];z,lab=aggregate4(ps,variant,'objective');tc=self.bank.b4[variant][0] if prior is None else prior[variant];mask=ro(q['t'][z['f']]<frontier_ms-32000);args=(q,z,lab,tc,mask) if variant=='window' else (z,lab,tc,mask);out[variant+'_fitmodel']=DeferredCall.bind(a.fitmodel,*args,prior_role=role)
                # Preserve source teacher function and its exact earlier-month provider;
                # native evidence is exported separately, not substituted for historical source.
                out[variant+'_teacher_design']=DeferredCall.bind(a.design,z,tc,prior_role=role)
                # Source teacher's sampling, seed and original cut remain unchanged.
                # Native mature comparator rows are a separate explicit provider.
                eligible=[p for p in ps if p['valid'] and p['comparator']>0]
                f=np.array([p['meta']['fill'] for p in eligible],'i4');ss=np.array([p['side'] for p in eligible],'i1');r=np.array([p['comparator'] for p in eligible],'i4')
                def read(m,kind,q0,g0):
                    if kind!='source':raise ValueError('teacher source required')
                    return f,ss,r
                provider=SimpleNamespace(**vars(V[loss]));provider.read=read
                fn=oriented_teacher(a.teacher,VARIANTS[variant]/'run04.py','cash',loss,V=provider)
                out[variant+'_native_teacher']=DeferredCall.bind(fn,q,gaps(q),self.parent.month,frontier_ms,prior_role='native-mature-comparator')
        else:
            z=aggregate5(ps,'objective');a=F5[loss];b0=G5[loss];tc,co=(self.bank.b4['window'][0],self.bank.c5) if prior is None else prior;p=a.predict(q,z,tc,co)
            out['fit']=DeferredCall.bind(a.fit,q,z,tc,prior_role=role);out['confidence']=DeferredCall.bind(a.table,z,p,prior_role=role)
            for th in b0.TH:out[f'proposal_{th}']=DeferredCall.bind(b0.train_table,q,z,p,th,prior_role=role)
        return out
    def fit(self,*a,**k):raise PermissionError('Training disabled')
