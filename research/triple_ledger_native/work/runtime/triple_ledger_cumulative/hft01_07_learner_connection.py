"""Original HFT01 and HFT07 pretraining learners and received evidence.
No fitting, promotion, substitute model bank or trading authority.
"""
from hft08_parent_memory_connection import *
H1={};T7={};S7B={}
B1=D/'HFT01'
for loss in (False,True):
    l=lib(W/'hft01_loss_observer.so' if loss else B1/'native.so',{'counts':[P,I,P,I,P],'extract':[P,I,P,P,I]+[P]*8+[I],'replay':[P,I,P,P,I]+[P]*6+[I,I,P,P]})
    H1[loss]=namespace(B1/'run.py',('extract','subset','basis','ridge','trainrows','fit','_predict','predict','replay'),('FAMILIES','MODES','DUR','HI','LEVEL'),DLL=l,DIMS=96,A=11,L=3,H=7,M=8,LAT=R.LAT)
    l=lib(W/'hft07_temporal_loss.so' if loss else B7/'temporal.so',{'surface':[P,I,P,P,I]+[P]*14,'play':[P,I]+[P]*21+[I]+[P]*9})
    T7[loss]=SimpleNamespace(**original_defs(B7/'run07.py',('prefix','prepare','basis','fitteacher','design','fit','predict','calibrate','apply','replay'),('K','H','A','T','HZ','LAT','tar','hz','cush'),dict(np=np,ptr=ptr,P=A6[loss],V=V[loss],L=l)))
    S7B[loss]=namespace(B7/'persistence07.py',('labels','fit','predict','calibrate','apply'),(),A=T7[loss],V=V[loss])

def one(q,f,s,r,loss):
    z=H1[loss].extract(q,np.array([f],'i4'),np.array([s],'i1'),True);z['r']=np.array([r],'i4');z['ix']=np.array([0],'i4');return z

def native_one_batch(rows):
    return concatenate(rows)

class HFT1Receiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.packets={};self.lanes={}
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        p=self.parent.packet(j);f=int(p['meta']['fill']);s=p['side'];b=p['book'];r=int(p['signed']['r'][0]);end=p['end'];loss=b==2
        signed=one(self.q[:end],f,s,r,False);obj=one(self.q[:end],f,s,r,True) if loss else signed
        src=None;cr=p['comparator'];e=f+cr+1
        if p['valid'] and cr>0 and e<end:src=one(self.q[:e+1],f,s,cr,loss)
        out=dict(p=p,signed=signed,objective=obj,source=src);self.packets[j]=out;return out
    def connect(self):
        stats=Counter();bybook=Counter();srcbook=Counter()
        for l in self.parent.lane_map:
            key=ast.literal_eval(l['key']);ps=[self.packet(j) for j in l['paths']];b,s=l['teacher'];assert all((v['p']['book'],v['p']['side'])==(b,s) for v in ps)
            if not ps:continue
            z=native_one_batch([v['objective'] for v in ps]);self.lanes[key]=dict(paths=ps,teacher=(b,s));stats.update(paths=len(ps),origins=1,events=len(z['o']),action_labels=int(z['k'].sum()),distribution_labels=int(z['zk'].sum()),nonempty=int(len(z['o'])>0));bybook[b]+=int(z['k'].sum());srcbook[b]+=sum(v['source'] is not None for v in ps)
        return dict(stats,recipient_lanes=len({k[0] for k in self.lanes}),policy_variants=list(H1[False].MODES),action_labels_by_book=dict(bybook),source_paths_by_book=dict(srcbook),frozen_bank_recovered=False,fit_called=False,authority_changed=False)
    def fit_arguments(self,key,frontier_ms):
        lane=self.lanes[key];b,s=lane['teacher'];ps=[v for v in lane['paths'] if self.q['t'][v['p']['ready']]<frontier_ms];out={}
        if not ps:return out
        z=native_one_batch([v['objective'] for v in ps]);ss=[v['source'] for v in ps if v['source'] is not None];src=native_one_batch(ss) if ss else H1[b==2].subset(z,np.empty(0,'i4'));q=self.q[:np.searchsorted(self.q['t'],frontier_ms,side='left')]
        out['original_fit']=DeferredCall.bind(H1[b==2].fit,q,z,src,frontier_ms,prior_role='native-mature-main-and-comparator')
        # The original 7 policies remain callable. A real caller-supplied trained
        # book bank is required; do not fabricate an original missing bank.
        return out
    def forecast(self,key,models,frontier_ms):
        lane=self.lanes[key];b,_=lane['teacher'];ps=[v for v in lane['paths'] if self.q['t'][v['p']['ready']]<frontier_ms]
        if not ps:return {},[]
        if models is None:raise ValueError('HFT01 original model bank not recovered; explicit book prior required')
        return H1[b==2].predict(native_one_batch([v['objective'] for v in ps]),models)
    def policy(self,j,models,gates,frontier_ms):
        # Bounded path only: original native memory replay must not read past
        # observed Actual settlement. Lane-wide original memory requires native
        # per-path endpoint support; do not call unbounded collective replay.
        p=self.packet(j);b=p['p']['book'];assert self.q['t'][p['p']['ready']]<frontier_ms
        if models is None or gates is None:raise ValueError('Original bank and gate required')
        z=p['objective'];fn=H1[b==2];pred,_=fn.predict(z,models)
        return {name:fn.replay(self.q[:p['p']['end']],z,pred,name,gates[name]) for name in fn.MODES}
    def fit(self,*a,**k):raise PermissionError('Training disabled')

class HFT7LearnerReceiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.month=parent.month;self.bank=pin_bank(B7,f'model_{self.month}.npz');self.persist=pin_bank(B7,f'persist_model_{self.month}.npz');self.packets={};self.lanes={};self.pre=H7.prefix(self.q[:max(int(x['ready'])+1 for x in parent.records)])
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        p=self.parent.packet(j);f=p['signed']['f'];s=p['signed']['s'];r=p['signed']['r'];b=p['book'];loss=b==2;end=p['end'];q=self.q[:end];pre=tuple(x[:end] for x in self.pre);ix=np.array([0],'i4');signed=T7[False].prepare(q,f,s,r,ix,pre);obj=T7[loss].prepare(q,f,s,r,ix,pre) if loss else signed;src=None;cr=p['comparator'];e=int(f[0])+cr+1
        if p['valid'] and cr>0 and e<end:
            src=T7[loss].prepare(self.q[:e+1],f,s,np.array([cr],'i4'),ix,tuple(x[:e+1] for x in self.pre),True)
        out=dict(p=p,signed=signed,objective=obj,source=src);self.packets[j]=out;return out
    def connect(self):
        stats=Counter();bybook=Counter();srcbook=Counter()
        for l in self.parent.lane_map:
            key=ast.literal_eval(l['key']);ps=[self.packet(j) for j in l['paths']];b,s=l['teacher'];assert all((v['p']['book'],v['p']['side'])==(b,s) for v in ps)
            if not ps:continue
            z=aggregate6(ps,'objective');stats.update(paths=len(ps),origins=1,events=len(z['ord']),known_labels=int(z['k7'].sum()),persistence_labels=int(S7B[b==2].labels(z).sum()),nonempty=int(len(z['ord'])>0));bybook[b]+=int(z['k7'].sum());srcbook[b]+=sum(v['source'] is not None for v in ps);self.lanes[key]=dict(paths=ps,teacher=(b,s))
        return dict(stats,recipient_lanes=len({k[0] for k in self.lanes}),labels_by_book=dict(bybook),source_paths_by_book=dict(srcbook),fit_called=False,authority_changed=False)
    def fit_arguments(self,key,frontier_ms,prior=None):
        lane=self.lanes[key];b,s=lane['teacher'];ps=[v for v in lane['paths'] if self.q['t'][v['p']['ready']]<frontier_ms];out={}
        if not ps:return out
        loss=b==2;u=T7[loss];sp=S7B[loss];z=aggregate6(ps,'objective');q=self.q[:np.searchsorted(self.q['t'],frontier_ms,side='left')];bank,persist=(self.bank,self.persist) if prior is None else prior;role='frozen-reference-signature-only' if prior is None else 'caller-supplied-book-prior';tc=bank['teacher'];src=[v for v in ps if v['source'] is not None]
        if src:
            z0=aggregate6(src,'source');fn=oriented_teacher(u.fitteacher,B7/'run07.py','v',loss);out['source_teacher']=DeferredCall.bind(fn,q,z0,prior_role='native-mature-comparator')
        for i in range(3):
            out[f'fit_{i}']=DeferredCall.bind(u.fit,z,tc,i,prior_role=role);p,_=u.predict(z,tc,bank[f'{i}_co'],bank[f'{i}_ref'],i);out[f'calibrate_{i}']=DeferredCall.bind(u.calibrate,z,p,prior_role=role)
        out['persistence_fit']=DeferredCall.bind(sp.fit,z,tc,prior_role=role);out['persistence_calibrate']=DeferredCall.bind(sp.calibrate,z,sp.predict(z,tc,persist['co']),prior_role=role)
        return out
    def fit(self,*a,**k):raise PermissionError('Training disabled')
