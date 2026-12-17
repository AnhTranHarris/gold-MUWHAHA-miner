"""Original DDEI09 regret/elastic morphology and DDEI10 reserve atlas.
Native book-specific pretraining histories; no fitting or order authority.
"""
from ddei07_08_morphology_connection import *
ROOT9=W/'original_ddei09_10'; B9=ROOT9/'DDEI09'; B10=ROOT9/'DDEI10'
PINS9={n:h for h,n in (line.split(maxsplit=1) for line in (B9/'SHA256SUMS').read_text().splitlines() if line.strip())}
for n in ('DDEI09/run.py','DDEI09/reserve.cpp','DDEI10/run.py','DDEI10/atlas.cpp'):
    if sha(ROOT9/n)!=PINS9[n]:raise ValueError('Original source mismatch: '+n)
LIB9=lib(B9/'reserve.so',{'reserve':[P,I,P,P,P,P,I,P,P],'shape':[P,I,P,P,P,P,I,P]})
LIB10=lib(B10/'atlas.so',{'atlas':[P,I,P,P,P,I,P,P]})
D9=namespace(B9/'run.py',('augment','build','targets','fit','pred','gate'),('FAMS',),A=D7,R=D6,L=LIB9,LAT=[0,250,1000])
D10=namespace(B10/'run.py',('calc','pycheck'),('NAMES',),L=LIB10,R=D6)
FIELDS9=FIELDS+('shape','res','resknown','signed_res')

def reserve_inputs(q,z,loss=False):
    # Original source on each legally observed path prefix; Actual ends at settlement.
    n=len(z['x']);res=np.zeros((n,12),'f4');shape=np.zeros((n,16),'f4');known=np.zeros(n,bool)
    for j,e in enumerate(z['end']):
        ix=np.flatnonzero(z['i']==j)
        if not len(ix):continue
        if np.any(z['f'][j]+z['o'][ix]>=e):raise ValueError('Event beyond book endpoint')
        a=D9.augment(q[:int(e)],dict(f=z['f'][j:j+1],s=z['s'][j:j+1],i=np.zeros(len(ix),'i4'),o=z['o'][ix]))
        res[ix]=a['res'];shape[ix]=a['shape'];known[ix]=a['resknown']
    # Keep signed source values intact. Loss objective orientation swaps
    # gain/risk and reverses signed cash extrema, not physical path features.
    oriented=res.copy()
    if loss:
        oriented[:,:3]=res[:,3:6];oriented[:,3:6]=res[:,:3]
        oriented[:,6:9]=-res[:,6:9];oriented[:,9:12]=res[:,3:6]-res[:,6:9]
    return dict(z,shape=shape,signed_res=res,res=oriented,resknown=known)

def atlas_inputs(q,z):
    # The original atlas is descriptive signed cents, not a fitted policy.
    rows=np.zeros((len(z['f']),4,2,3,2,2,11),'i8');strict=np.zeros(len(rows),'i8')
    for j,e in enumerate(z['end']):
        if z['r'][j]<=0:continue
        rows[j],strict[j]=D10.calc(q[:int(e)],z['f'][j:j+1],z['s'][j:j+1],z['r'][j:j+1])
    return rows,strict

def archive_bank9(month):
    if month==1:return None
    m=pin_bank(B9,f'models_{month}.npz');g=pin_bank(B9,f'gates_{month}.json')
    return ({(nm,i):tuple(m[f'{nm}_{i}_t{j}'] for j in range(2)) for nm in ('actual','ledger') for i in range(8)},
            {(nm,i):tuple(m[f'{nm}_{i}_{j}'] for j in range(3)) for nm in D9.FAMS for i in range(8)},g)

class DDEI0910Receiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.month=parent.month;self.complete=parent.complete;self.bank=archive_bank9(self.month);self.lanes={}
    def connect(self):
        counts=Counter();books={}
        for key,lane in self.parent.lanes.items():
            b,s=lane['teacher_role'];a=reserve_inputs(self.q,lane['direct'],b==2);t=reserve_inputs(self.q,lane['teacher'],b==2);r=reserve_inputs(self.q,lane['reference']);pol={}
            atlas={nm:atlas_inputs(self.q,z) for nm,z in (('direct',a),('teacher',t),('reference',r))}
            if self.bank is not None:
                teachers,mods,gates=self.bank
                for nm in D9.FAMS:
                    p,*_=D9.pred(r,nm,teachers,mods);lo,hi=gates[nm]
                    for role,th in [('profit',[1e9,hi]),('loss',[lo,1e9]),('combined',[lo,hi])]:
                        rr=D6.choose(r,p,th);rr[~r['matched']]=-1;pol[nm,role]=rr
            self.lanes[key]=dict(teacher_role=(b,s),direct=a,teacher=t,reference=r,policies=pol,atlas=atlas)
            n=dict(paths=len(a['f']),direct_known=int(a['known'].sum()),teacher_known=int(t['known'].sum()),direct_reserve=int(a['resknown'].sum()),teacher_reserve=int(t['resknown'].sum()),teacher_atlas_strict=int(atlas['teacher'][1].sum()),teacher_atlas_observations=int(atlas['teacher'][0][...,0].sum()),reference_policies=len(pol),matched=int(a['matched'].sum()))
            counts.update(n,origins=1);books.setdefault(b,Counter()).update(n)
        return dict(counts,recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},original_families=list(D9.FAMS),elastic_width=16,reserve_width=12,atlas_cohort_shape=[4,2,3,2,2,11],fit_called=False,authority_changed=False,complete_native_month=self.complete)
    def independent_direct(self,key,prior):return reserve_inputs(self.q,self.parent.independent_direct(key,prior),self.lanes[key]['teacher_role'][0]==2)
    def fit_arguments(self,key,history,direct=None):
        m=history['meta'];lane=history['lane'];a=history['direct'] if direct is None else direct;t=history['teacher']
        if not m['complete_history'] or m['month']!=self.month-1 or ast.literal_eval(lane['key'])!=key:raise ValueError('Original complete prior-month lane required')
        if not np.array_equal(a['identity'],t['identity']):raise ValueError('Direct and teacher identity mismatch')
        a,t,_=earlier_fit_inputs(a,t)
        return DeferredCall.bind(D9.fit,a,t,prior_role='independent-ddei09-prior-month')
    def calibration_arguments(self,key,history,prior_q,bank,cut):
        m=history['meta'];lane=history['lane'];a=history['direct'];b=lane['teacher_role'][0]
        if not m['complete_history'] or m['month']!=self.month-1 or ast.literal_eval(lane['key'])!=key or bank['lane']!=key or bank['domain']!='independent_ddei09' or bank['fit_through_ms']>=cut:raise ValueError('Independent prior bank and calibration required')
        q=prior_q[:m['quote_count']]
        if hashlib.sha256(memoryview(q)).hexdigest()!=m['quote_sha256']:raise ValueError('Prior quote identity mismatch')
        source=SimpleNamespace(choose=D6.choose,score=clone(D6.score,grade=grade_provider(a,b==2)))
        return DeferredCall.bind(clone(D9.gate,R=source),q,gaps(q),a,bank['teachers'],bank['models'],cut,prior_role='independent-ddei09-calibration')
    def policy_lane(self,key,bank,direct=None):
        if bank['lane']!=key or bank['domain']!='independent_ddei09' or bank['fit_through_ms']>=int(self.q['t'][0]):raise ValueError('Independent earlier book bank required')
        a=self.lanes[key]['direct'] if direct is None else direct;out={}
        for nm in D9.FAMS:
            p,*_=D9.pred(a,nm,bank['teachers'],bank['models']);lo,hi=bank['gates'][nm]
            for role,th in [('profit',[1e9,hi]),('loss',[lo,1e9]),('combined',[lo,hi])]:
                rr=D6.choose(a,p,th);rr[~a['matched']]=-1;out[nm,role]=rr
        return dict(requests=out,research_only=True,authority_changed=False)
    def grade_lane(self,key,requests,lat,direct=None):
        a=self.lanes[key]['direct'] if direct is None else direct;b=self.lanes[key]['teacher_role'][0]
        return clone(D6.score,grade=grade_provider(a,b==2))(self.q,self.parent.parent.g,a,requests,a['matched'],lat)
    def interfaces(self,key):
        return dict(reserve=reserve_inputs,atlas=atlas_inputs,atlas_original=D10.calc,feature=D7.feature,basis=D7.basis,targets=D9.targets,prototype_fit=D7.proto_fit,prototype_prediction=D7.proto_pred,design=D9.build,ridge=D7.ridge,fit_arguments=partial(self.fit_arguments,key),calibration_arguments=partial(self.calibration_arguments,key),policy=partial(self.policy_lane,key),grade=partial(self.grade_lane,key),independent_parent=partial(self.independent_direct,key))
    def publish(self,path):
        meta=dict(month=self.month,complete_history=self.complete,quote_count=len(self.q),quote_sha256=hashlib.sha256(memoryview(self.q)).hexdigest(),lanes=[],fit_called=False,authority_changed=False);out={}
        for i,(key,lane) in enumerate(self.lanes.items()):
            meta['lanes'].append(dict(key=repr(key),teacher_role=list(lane['teacher_role'])))
            for kind in ('direct','teacher','reference'):
                for k,v in lane[kind].items():out[f'{i}_{kind}_{k}']=v
                out[f'{i}_{kind}_atlas'],out[f'{i}_{kind}_atlas_strict']=lane['atlas'][kind]
        out['meta']=np.asarray(json.dumps(meta));np.savez(path,**out)
        return dict(history_lanes=len(self.lanes),complete_month=self.complete)
    def fit(self,*args,**kwargs):raise PermissionError('Training disabled')

def load_history9(path,key):
    with np.load(path,allow_pickle=False) as a:
        m=json.loads(str(a['meta']));i=next(i for i,v in enumerate(m['lanes']) if ast.literal_eval(v['key'])==key)
        return {kind:{k:a[f'{i}_{kind}_{k}'] for k in FIELDS9} for kind in ('direct','teacher','reference')}|dict(meta=m,lane=m['lanes'][i],atlas={kind:(a[f'{i}_{kind}_atlas'],a[f'{i}_{kind}_atlas_strict']) for kind in ('direct','teacher','reference')})
