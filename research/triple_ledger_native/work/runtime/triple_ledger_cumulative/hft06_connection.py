"""Original HFT06 arrival/progression recipient contracts; frozen reference only."""
from hft04_05_connection import *
import collections
B6=D/'HFT06';A6={};M6={}
for loss in (False,True):
    l=lib(W/f'hft06_{"loss" if loss else "original"}.so',{'labels':[P,I,P,P,I]+[P]*16})
    A6[loss]=namespace(B6/'run06.py',('prepare','base','teacher','tpred','design','fit','predict','fitref','predref','replay'),('A','LAT','CUT','W','TAR'),H=H[loss],U=U[loss,'window'],V=V[loss],R=R,L=l,heapq=heapq,collections=collections)
    l=lib(W/'hft06_progress.so',{'play':[P,I]+[P]*23+[I]+[P]*9})
    M6[loss]=namespace(B6/'progress06.py',('fitmix','predict','calibrate','apply','replay'),('MODES',),A=A6[loss],A0=13,V=V[loss],L=l)

class Frozen6:
    def __init__(self,m):
        self.a=full_pin(B6,f'model_{m}.npz');self.g=full_pin(B6,f'gate_{m}.json');self.p=full_pin(B6,f'progress_model_{m}.npz');self.pg=full_pin(B6,f'progress_gate_{m}.json')
    def requests(self,q,z):
        a=A6[False];b=M6[False];t=self.a['teacher'];p=[a.predict(z,t,self.a[f'co{i}'],i) for i in range(3)];rp=a.predref(z,t,self.a['refco']);out={}
        for nm,ki,mode in [('native',0,0),('geometry',1,0),('ledger',2,0),('dual',2,2),('progression',2,3),('target_profit',2,5),('target_dual',2,4),('challenge_target',2,5),('challenge_dual',2,4)]:
            out[nm]=a.replay(q,z,p[ki],*self.g.get(nm,[.30,.35]),mode,refpred=rp)
        t=self.p['teacher'];p={i:b.apply(z,b.predict(z,t,self.p[f'{i}_co'],self.p[f'{i}_ti'],i),self.p[f'{i}_tab']) for i in (0,2)};rp=a.predref(z,t,self.p['rc'])
        for nm,ki,mode in b.MODES+[('dual_challenge',2,3)]:
            out['mix_'+nm]=b.replay(q,z,p[ki],rp,self.pg.get(nm,[.30,.35,.30,.35]),mode)
            if nm=='dual_challenge':continue
            for role in (0,1):
                g=list(self.pg[nm]);g[(1-role)*2:(1-role)*2+2]=[1e6,1.1];out['mix_'+nm+('_profit' if role else '_recovery')]=b.replay(q,z,p[ki],rp,g,mode)
        return out

def aggregate6(ps,kind):
    zs=[p[kind] for p in ps];z={k:ro(np.concatenate([a[k] for a in zs])) for k in zs[0] if k not in ('off','i','ix')};cts=np.array([len(a['x']) for a in zs],'i4');z['off']=ro(np.r_[0,np.cumsum(cts)].astype('i4'));z['i']=ro(np.repeat(np.arange(len(ps),dtype='i4'),cts));z['ix']=ro(np.arange(len(ps),dtype='i4'));return z

class HFT6Receiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.bank=Frozen6(parent.month);self.packets={};self.lanes={}
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        p=self.parent.packet(j);m=p['meta'];b=p['book'];s=p['side'];q=self.q[:p['end']];f=np.array([m['fill']],'i4');side=np.array([s],'i1');r=p['signed']['r'];ix=np.array([0],'i4');signed=A6[False].prepare(q,f,side,r,ix);obj=A6[True].prepare(q,f,side,r,ix) if b==2 else signed
        out=dict(meta=m,book=b,side=s,ready=p['ready'],end=p['end'],comparator=p['comparator'],signed=signed,objective=obj);self.packets[j]=out;return out
    def connect(self):
        stats=Counter();bybook=Counter()
        for l in self.parent.lane_map:
            key=ast.literal_eval(l['key']);ps=sorted([self.packet(j) for j in l['paths']],key=lambda p:(p['meta']['fill'],p['meta']['identity']));b,s=l['teacher'];assert all((p['book'],p['side'])==(b,s) for p in ps)
            if not ps:continue
            z=aggregate6(ps,'signed');obj=aggregate6(ps,'objective');req=self.bank.requests(self.q,z);self.lanes[key]=dict(paths=ps,teacher=(b,s),signed=z,objective=obj,reference_requests=req);known=int(obj['k'].sum());stats.update(paths=len(ps),events=len(obj['ord']),known_labels=known,nonempty=int(len(obj['ord'])>0),policy_interfaces=len(req),reference_requests=sum(len(r['req']) for r in req.values()));bybook[b]+=known
        return dict(stats,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),labels_by_book=dict(bybook),fit_called=False,authority_changed=False)
    def fit_arguments(self,key,frontier_ms,prior=None):
        h=self.lanes[key];b,s=h['teacher'];ps=[p for p in h['paths'] if self.q['t'][p['ready']]<frontier_ms]
        if not ps:return {}
        a=A6[b==2];m=M6[b==2];z=aggregate6(ps,'objective');t,prog=(self.bank.a['teacher'],self.bank.p) if prior is None else prior;role='frozen-reference-signature-only' if prior is None else 'caller-supplied-book-prior';out={f'fit_{i}':DeferredCall.bind(a.fit,z,t,i,prior_role=role) for i in range(3)};out['fitref']=DeferredCall.bind(a.fitref,z,t,prior_role=role)
        src=[]
        for p0 in ps:
            rr=p0['comparator'];f=int(p0['meta']['fill']);end=f+rr+1
            if rr<=0 or end>=p0['end']:continue
            z0=a.prepare(self.q[:end+1],np.array([f],'i4'),np.array([p0['side']],'i1'),np.array([rr],'i4'),np.array([0],'i4'));src.append(dict(source=z0))
        if src:
            st=aggregate6(src,'source');fn=oriented_teacher(a.teacher,B6/'run06.py','cash',b==2)
            out['native_teacher']=DeferredCall.bind(fn,self.q[:np.searchsorted(self.q['t'],frontier_ms,side='left')],st,prior_role='native-mature-comparator')
        for i in (0,2):
            out[f'fitmix_{i}']=DeferredCall.bind(m.fitmix,z,prog['teacher'],i,prior_role=role);p=m.predict(z,prog['teacher'],prog[f'{i}_co'],prog[f'{i}_ti'],i);out[f'calibrate_{i}']=DeferredCall.bind(m.calibrate,z,p,prior_role=role)
        return out
    def fit(self,*a,**k):raise PermissionError('Training disabled')
