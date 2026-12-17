"""Original DDEI07 morphology/renewal and DDEI08 ledger-morph application.
Read-only source functions and native DDEI06 histories. No fitting, gate
selection, policy activation or order authority in the ordinary driver.
"""
from ddei06_event_transition_connection import *
from sklearn.cluster import MiniBatchKMeans

ROOT=W/'original_ddei07_08'; B7=ROOT/'DDEI07'
PINS7={n:h for h,n in (line.split(maxsplit=1) for line in (B7/'SHA256SUMS').read_text().splitlines() if line.strip())}
for name in ('DDEI07/run.py','DDEI07/morph.cpp','DDEI08/full.py','DDEI07/dependencies.json'):
    if sha(ROOT/name)!=PINS7[name]:raise ValueError(f'Original DDEI07/08 source mismatch: {name}')
MORPH=lib(B7/'morph.so',{'morph':[P,I,P,P,P,P,P,I,P]})
NAMES=('add','feature','basis','ridge','targs','proto_fit','proto_pred','build','fit','predict','gate')
D7=namespace(B7/'run.py',NAMES,('FAMS','BASE','MOR','CLOCK','DISTR'),L=MORPH,R=D6,LAT=[0,250,1000],MiniBatchKMeans=MiniBatchKMeans)
FIELDS=E_FIELDS+P_FIELDS+('morph','entrytime')

def augment(q,z):
    a=D7.add(q,dict(z));assert a['morph'].shape==(len(a['x']),24)
    return a

def archive_bank7(month):
    if month==1:return None
    m=pin_bank(B7,f'models_{month}.npz');g=pin_bank(B7,f'gates_{month}.json')
    return ({i:tuple(m[f'teacher_{i}_{j}'] for j in range(2)) for i in range(8)},
            {(nm,i):tuple(m[f'{nm}_{i}_{j}'] for j in range(2)) for nm in D7.FAMS for i in range(8)},g)

def earlier_fit_inputs(a,t):
    days=np.unique(a['day']);c1=max(1,int(len(days)*.30));c2=max(2,int(len(days)*.65))
    if c2>=len(days):raise ValueError('Original DDEI07 chronological split unavailable')
    c1=int(days[c1])*86400000;c2=int(days[c2])*86400000
    # Preserve original 30-second embargo and fit cut; additionally exclude
    # receiver evidence not yet mature, rather than falsely labeling unresolved.
    a=dict(a,valid=a['valid']&(a['ready_ms'][a['i']]<c2));t=dict(t,valid=t['valid']&(t['ready_ms'][t['i']]<c1))
    keep=a['valid']&a['known']&(a['entrytime'][a['i']]>=c1)&(a['entrytime'][a['i']]<c2-30000)
    if not np.any(keep):raise ValueError('No mature direct DDEI07 fit targets')
    return a,t,c2

class DDEI0708Receiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.month=parent.month;self.complete=parent.complete;self.bank=archive_bank7(self.month);self.lanes={}
    def connect(self):
        counts=Counter();books={}
        for key,lane in self.parent.lanes.items():
            b,s=lane['teacher_role'];d=augment(self.q,lane['direct']);t=augment(self.q,lane['teacher']);r=augment(self.q,lane['reference']);pol={}
            if self.bank is not None:
                teachers,mods,gates=self.bank
                for nm in D7.FAMS:
                    p,prob=D7.predict(r,nm,teachers,mods);lo,hi=gates[nm]
                    for role,th in [('profit',[1e9,hi]),('loss',[lo,1e9]),('combined',[lo,hi])]:
                        rr=D6.choose(r,p,th);rr[~r['matched']]=-1;pol[nm,role]=rr
                # DDEI08 full.py uses the same LMEM profit policy, only active
                # when the original frozen profit gate is below 1e8.
                rr=pol['ledger_morph','profit'].copy() if gates['ledger_morph'][1]<1e8 else r['r'].copy();rr[~r['matched']]=-1
            else:rr=r['r'].copy();rr[~r['matched']]=-1
            self.lanes[key]=dict(teacher_role=(b,s),direct=d,teacher=t,reference=r,policies=pol,ddei08_reference=rr)
            n=dict(paths=len(d['f']),direct_events=len(d['x']),direct_known=int(d['known'].sum()),teacher_events=len(t['x']),teacher_known=int(t['known'].sum()),frozen_policies=len(pol),frozen_requests=sum(len(v) for v in pol.values()),ddei08_reference_requests=int((rr>0).sum()),matched=int(d['matched'].sum()))
            counts.update(n,origins=1);books.setdefault(b,Counter()).update(n)
        return dict(counts,recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},original_families=list(D7.FAMS),morphology_width=24,combined_width=102,fit_called=False,authority_changed=False,complete_native_month=self.complete)
    def independent_direct(self,key,prior):return augment(self.q,self.parent.independent_direct(key,prior))
    def fit_arguments(self,key,history,direct=None):
        m=history['meta'];lane=history['lane'];a=history['direct'] if direct is None else direct;t=history['teacher']
        if not m['complete_history'] or m['month']!=self.month-1 or ast.literal_eval(lane['key'])!=key:raise ValueError('Original complete preceding-month lane required')
        if not np.array_equal(a['identity'],t['identity']):raise ValueError('Direct and teacher identity mismatch')
        a,t,_=earlier_fit_inputs(a,t)
        return DeferredCall.bind(D7.fit,a,t,prior_role='independent-ddei07-prior-month')
    def calibration_arguments(self,key,history,prior_q,bank,cut):
        m=history['meta'];lane=history['lane'];a=history['direct'];b=lane['teacher_role'][0]
        if not m['complete_history'] or m['month']!=self.month-1 or ast.literal_eval(lane['key'])!=key or bank['lane']!=key or bank['domain']!='independent_ddei07' or bank['fit_through_ms']>=cut:raise ValueError('Independent preceding-month bank and calibration required')
        q=prior_q[:m['quote_count']]
        if hashlib.sha256(memoryview(q)).hexdigest()!=m['quote_sha256']:raise ValueError('Prior quote identity mismatch')
        # Preserve exact scoring and gate search but bind each path's legal
        # observation endpoint and book-specific cash orientation.
        source=SimpleNamespace(choose=D6.choose,score=clone(D6.score,grade=grade_provider(a,b==2)))
        gate=clone(D7.gate,R=source)
        return DeferredCall.bind(gate,q,gaps(q),a,bank['teachers'],bank['models'],cut,prior_role='independent-ddei07-prior-calibration')
    def policy_lane(self,key,bank,direct=None):
        if bank['lane']!=key or bank['domain']!='independent_ddei07' or bank['fit_through_ms']>=int(self.q['t'][0]):raise ValueError('Independent earlier book bank required')
        a=self.lanes[key]['direct'] if direct is None else direct;out={}
        for nm in D7.FAMS:
            p,pr=D7.predict(a,nm,bank['teachers'],bank['models']);lo,hi=bank['gates'][nm]
            for role,th in [('profit',[1e9,hi]),('loss',[lo,1e9]),('combined',[lo,hi])]:
                rr=D6.choose(a,p,th);rr[~a['matched']]=-1;out[nm,role]=rr
        rr=out['ledger_morph','profit'].copy() if bank['gates']['ledger_morph'][1]<1e8 else a['r'].copy();rr[~a['matched']]=-1
        return dict(requests=out,ddei08=rr,research_only=True,authority_changed=False)
    def grade_lane(self,key,requests,lat,direct=None):
        a=self.lanes[key]['direct'] if direct is None else direct;b=self.lanes[key]['teacher_role'][0]
        return clone(D6.score,grade=grade_provider(a,b==2))(self.q,self.parent.g,a,requests,a['matched'],lat)
    def interfaces(self,key):
        return dict(morphology=D7.add,feature=D7.feature,basis=D7.basis,targets=D7.targs,prototype_fit=D7.proto_fit,prototype_prediction=D7.proto_pred,design=D7.build,ridge=D7.ridge,fit_arguments=partial(self.fit_arguments,key),calibration_arguments=partial(self.calibration_arguments,key),policy=partial(self.policy_lane,key),grade=partial(self.grade_lane,key),independent_parent=partial(self.independent_direct,key))
    def publish(self,path):
        meta=dict(month=self.month,complete_history=self.complete,quote_count=len(self.q),quote_sha256=hashlib.sha256(memoryview(self.q)).hexdigest(),lanes=[],fit_called=False,authority_changed=False);out={}
        for i,(key,lane) in enumerate(self.lanes.items()):
            meta['lanes'].append(dict(key=repr(key),teacher_role=list(lane['teacher_role'])))
            for kind in ('direct','teacher','reference'):
                for k,v in lane[kind].items():out[f'{i}_{kind}_{k}']=v
        out['meta']=np.asarray(json.dumps(meta));np.savez(path,**out)
        return dict(history_lanes=len(self.lanes),complete_month=self.complete)
    def fit(self,*args,**kwargs):raise PermissionError('Training disabled')

def load_history7(path,key):
    with np.load(path,allow_pickle=False) as a:
        m=json.loads(str(a['meta']));i=next(i for i,v in enumerate(m['lanes']) if ast.literal_eval(v['key'])==key)
        return {kind:{k:a[f'{i}_{kind}_{k}'] for k in FIELDS} for kind in ('direct','teacher','reference')}|dict(meta=m,lane=m['lanes'][i])
