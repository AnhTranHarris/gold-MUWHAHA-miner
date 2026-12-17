"""Original DDEI06 event-transition hypotheses, book-native pretraining handoff.
Frozen source schedule, actual observed exit and virtual retrospective endpoints
are separate domains. No fitting, calibration selection or order authority.
"""
from hft02_03_connection import *
from functools import partial
import hashlib
B6=W/'original_ddei06/DDEI06'
PINS={Path(n).name:h for h,n in (line.split(maxsplit=1) for line in (B6/'SHA256SUMS').read_text().splitlines() if line.strip())}
DEP=json.loads((B6/'dependencies.json').read_text())
for name in ('research.py','events.cpp','dependencies.json'):
    assert sha(B6/name)==PINS[name]
DLL=lib(B6/'events.so',{'scan':[P,I,P,P,P,I,P,P,P]})
FNS=('grade','scan','prepare','design','ridge','teacher','feat','fit','pred','choose','score','calibrate')
D6=namespace(B6/'research.py',FNS,('FAMS',),S=64,F=78,L=DLL,LAT=[0,250,1000])
E_FIELDS=('x','o','i','j','req','valid','group','v','k','delta','known')
P_FIELDS=('f','s','r','ix','day','base','bk','rel','ready_ms','end','identity','matched')

def frozen_parent(month):
    """Original research.frozen arithmetic, same three pinned artifacts."""
    paths=(W/'original_h06r_cycle4c'/f'decisions_{month}.npz',W/'original_h06r_cycle4p/H06R4S'/f'changes_{month}.npz',W/'original_h06r_cycle4u_4x/H06R4X'/f'changes_{month}.npz')
    names=(f'H06R4C/decisions_{month}.npz',f'H06R4S/changes_{month}.npz',f'H06R4X/changes_{month}.npz')
    for p,n in zip(paths,names):assert sha(p)==DEP['working_decisions'][n]
    d=freeze.load_entries(month,'R99 broad');f=d['fill_ordinal'];s=d['side']
    with np.load(paths[0],allow_pickle=False) as z:r=z['R99 broad'].astype('i4')
    for path,key in zip(paths[1:],('R99 broad_ledger_race_profit','R99 broad_ledger_profit')):
        with np.load(path,allow_pickle=False) as z:
            if key+'_index' in z:r[z[key+'_index']]=z[key+'_request']
    assert len(r)==len(f)
    out={(int(a),int(b)):int(c) for a,b,c in zip(f,s,r)}
    assert len(out)==len(f)
    return out

def archive_bank(month):
    if month==1:return None
    a=pin_bank(B6,f'models_{month}.npz');g=pin_bank(B6,f'gates_{month}.json')
    return {i:a[f'teacher_{i}'] for i in range(8)},{(n,i):a[f'{n}_{i}'] for n in D6.FAMS for i in range(8)},g

def prepare_one(q,g,record,request,matched,loss=False):
    f=int(record['fill']);s=int(record['side']);end=int(record['end']);ready=int(record['ready']);assert f<end<=ready+1<=len(q)
    def oriented_grade(*args):
        v,k=D6.grade(*args);return (-v if loss else v),k
    prepare=clone(D6.prepare,grade=oriented_grade)
    ff=np.array([f],'i4');ss=np.array([s],'i1');rr=np.array([request],'i4');z=prepare(q[:end],g[:end],ff,ss,rr,np.array([0],'i4'))
    z.update(ready_ms=np.array([int(q['t'][ready])],'i8'),end=np.array([end],'i4'),identity=np.asarray([record['identity']],'i8'),matched=np.asarray([matched],bool))
    assert z['x'].shape[1]==78
    return z

def concat(rows):
    off=np.cumsum([0]+[len(z['f']) for z in rows[:-1]],dtype='i4');a={k:ro(np.concatenate([z[k] if k!='i' else z[k]+off[i] for i,z in enumerate(rows)])) for k in E_FIELDS+P_FIELDS}
    a['ix']=ro(np.arange(len(a['f']),dtype='i4'));return a

def grade_provider(a,loss):
    ends={(int(f),int(s)):int(e) for f,s,e in zip(a['f'],a['s'],a['end'])}
    assert len(ends)==len(a['f'])
    def grade(q,g,f,s,r,lat):
        v=[];k=[]
        for i,(ff,ss) in enumerate(zip(f,s)):
            e=ends[int(ff),int(ss)];vv,kk=D6.grade(q[:e],g[:e],f[i:i+1],s[i:i+1],r[i:i+1],lat);v.append((-vv if loss else vv)[0]);k.append(kk[0])
        return np.asarray(v,'i8'),np.asarray(k,bool)
    return grade

class DDEI06Receiver:
    def __init__(self,front,complete=False):
        self.front=front;self.q=front.q;self.month=front.month;self.complete=bool(complete);self.cutoff=int(self.q['t'][-1])+1;self.g=gaps(self.q);self.frozen=frozen_parent(self.month);self.bank=archive_bank(self.month);self.packets={};self.lanes={}
    def packet(self,i):
        if i in self.packets:return self.packets[i]
        m=dict(self.front.records[i]);b=int(m['book']);s=int(m['side']);f=int(m['fill']);ex=int(m['exit']);ready=int(m['ready']);q=self.q
        valid=f+1<ex<ready and q['t'][ex]-q['t'][f]<=30000 and self.g[ex]==self.g[f]
        # Exact endpoint censoring. Virtual endpoint is not an Actual order.
        m['end']=ex+1 if b==0 and valid else ready+1 if b!=0 and valid else f+1
        cmp=int(m['reference']) if b==0 and valid and m['reference_known'][0] else ex-f-1 if b!=0 and valid else -1
        if b==0 and cmp>0:assert f+cmp+1==ex
        key=(f,s);matched=key in self.frozen;r=self.frozen.get(key,-1)
        # Original frozen parent reference is never assigned to an unmatched
        # opposite side. Own comparator is a distinct retrospective teacher.
        out=dict(record=m,source_matched=matched,source_ref=r,native_ref=cmp,source_signed=prepare_one(q,self.g,m,r,matched),source_objective=prepare_one(q,self.g,m,r,matched,b==2),teacher=prepare_one(q,self.g,m,cmp,valid,b==2),teacher_domain='actual_observed_request' if b==0 else 'matured_virtual_comparator')
        self.packets[i]=out;return out
    def connect(self):
        stat=Counter();books={}
        for lane in self.front.lane_map:
            key=ast.literal_eval(lane['key']);b,s=lane['teacher'];ps=sorted([self.packet(i) for i in lane['paths']],key=lambda p:(p['record']['fill'],p['record']['identity']))
            if not ps:continue
            assert all((p['record']['book'],p['record']['side'])==(b,s) for p in ps)
            a=concat([p['source_objective'] for p in ps]);t=concat([p['teacher'] for p in ps]);ref=concat([p['source_signed'] for p in ps]);pol={}
            if self.bank is not None:
                tc,co,gates=self.bank
                for nm in D6.FAMS:
                    p=D6.pred(ref,nm,tc,co);u,v=gates[nm]
                    for role,th in [('profit',[1e9,v]),('loss',[u,1e9]),('combined',[u,v]),('shadow',[0,0])]:
                        rr=D6.choose(ref,p,th);rr[~ref['matched']]=-1;pol[nm,role]=rr
            self.lanes[key]=dict(teacher_role=(b,s),direct=a,teacher=t,reference=ref,policies=pol,paths=ps)
            n=dict(paths=len(ps),matched=int(a['matched'].sum()),direct_events=len(a['x']),direct_known=int(a['known'].sum()),native_teacher_events=len(t['x']),native_teacher_known=int(t['known'].sum()),reference_policy_interfaces=len(pol),reference_requests=sum(len(v) for v in pol.values()))
            stat.update(n,origins=1);books.setdefault(b,Counter()).update(n)
        return dict(stat,recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},original_feature_width=78,original_hypotheses=list(D6.FAMS),fit_called=False,authority_changed=False,complete_native_month=self.complete)
    def independent_direct(self,key,prior):
        """Bind a genuine earlier independent source-policy request vector.
        Its quote-path outputs are retrospective only. Missing independent
        references stay -1, never substitute the opposite original route.
        """
        a=self.lanes[key];b,s=a['teacher_role'];z=a['direct']
        if prior['lane']!=key or prior['domain']!='independent_ddei06_parent' or prior['fit_through_ms']>=int(self.q['t'][0]):raise ValueError('independent earlier parent policy required')
        if not np.array_equal(prior['identity'],z['identity']):raise ValueError('source request path identity mismatch')
        r=np.asarray(prior['requests'],'i4');assert r.shape==z['r'].shape
        rows=[]
        for i,p in enumerate(a['paths']):rows.append(prepare_one(self.q,self.g,p['record'],int(r[i]),r[i]>0,b==2))
        return concat(rows)
    def fit_arguments(self,key,history,meta,direct=None):
        if not meta['complete_history'] or meta['month']!=self.month-1 or ast.literal_eval(history['lane']['key'])!=key:raise ValueError('original complete prior-month lane required')
        a=history['direct'] if direct is None else direct;t=history['teacher']
        if not np.array_equal(a['identity'],t['identity']):raise ValueError('direct/source path identity mismatch')
        days=np.unique(a['day']);c1=max(1,int(len(days)*.30));c2=max(2,int(len(days)*.65))
        if c2>=len(days) or not np.any(a['known']):raise ValueError('original chronological split or known direct targets unavailable')
        cut1=days[c1];cut2=days[c2];assert cut2>cut1
        # Source's original 30/35/35 split, with mandatory received maturity
        # at each fitting frontier. No labels from the later partition enter fits.
        zz=dict(a,known=a['known']&(a['ready_ms'][a['i']]<cut2*86400000));src=dict(t,known=t['known']&(t['ready_ms'][t['i']]<cut1*86400000))
        if not np.any(zz['known']):raise ValueError('no mature original direct fit targets')
        return DeferredCall.bind(D6.fit,zz,src,prior_role='original-previous-month-independent-book')
    def calibration_arguments(self,key,history,meta,prior_q,bank,cut):
        if not meta['complete_history'] or meta['month']!=self.month-1 or ast.literal_eval(history['lane']['key'])!=key or bank['lane']!=key or bank['domain']!='independent_ddei06':raise ValueError('original independent prior calibration required')
        a=history['direct'];b=history['lane']['teacher_role'][0];q=prior_q[:meta['quote_count']]
        if hashlib.sha256(memoryview(q)).hexdigest()!=meta['quote_sha256']:raise ValueError('prior quote identity mismatch')
        # Fitting cannot include any calibration-day observations.
        if bank['fit_through_ms']>=int(cut)*86400000:raise ValueError('prior fit overlaps calibration')
        score=clone(D6.score,grade=grade_provider(a,b==2));calibrate=clone(D6.calibrate,score=score)
        return DeferredCall.bind(calibrate,q,gaps(q),a,bank['teacher'],bank['models'],cut,prior_role='original-previous-month-independent-book')
    def policy_lane(self,key,bank,direct=None):
        if bank['lane']!=key or bank['domain']!='independent_ddei06' or bank['fit_through_ms']>=int(self.q['t'][0]):raise ValueError('independent earlier bank required')
        a=self.lanes[key]['direct'] if direct is None else direct;out={}
        for nm in D6.FAMS:
            p=D6.pred(a,nm,bank['teacher'],bank['models']);u,v=bank['gates'][nm]
            for role,th in [('profit',[1e9,v]),('loss',[u,1e9]),('combined',[u,v]),('shadow',[0,0])]:
                r=D6.choose(a,p,th);r[~a['matched']]=-1;out[nm,role]=r
        return dict(requests=out,research_only=True,authority_changed=False)
    def grade_lane(self,key,requests,lat,direct=None):
        a=self.lanes[key]['direct'] if direct is None else direct;b=self.lanes[key]['teacher_role'][0];score=clone(D6.score,grade=grade_provider(a,b==2))
        return score(self.q,self.g,a,requests,a['matched'],lat)
    def interfaces(self,key):
        return dict(scanner=D6.scan,geometry=D6.design,source_teacher=D6.teacher,direct_fit=partial(self.fit_arguments,key),calibration=partial(self.calibration_arguments,key),policy=partial(self.policy_lane,key),independent_parent=partial(self.independent_direct,key),grade=partial(self.grade_lane,key))
    def publish(self,path):
        meta=dict(month=self.month,complete_history=self.complete,cutoff_ms=self.cutoff,quote_count=len(self.q),quote_sha256=hashlib.sha256(memoryview(self.q)).hexdigest(),lanes=[],fit_called=False,authority_changed=False);out={}
        for i,(key,lane) in enumerate(self.lanes.items()):
            meta['lanes'].append(dict(key=repr(key),teacher_role=list(lane['teacher_role']),teacher_domains=[p['teacher_domain'] for p in lane['paths']]))
            for kind in ('direct','teacher','reference'):
                for k,v in lane[kind].items():out[f'{i}_{kind}_{k}']=v
        out['meta']=np.asarray(json.dumps(meta));np.savez(path,**out)
        return dict(history_lanes=len(self.lanes),complete_month=self.complete)
    def fit(self,*a,**kw):raise PermissionError('Training disabled')

def load_history(path,key):
    with np.load(path,allow_pickle=False) as a:
        m=json.loads(str(a['meta']));i=next(i for i,v in enumerate(m['lanes']) if ast.literal_eval(v['key'])==key);info=m['lanes'][i]
        return {kind:{k:a[f'{i}_{kind}_{k}'] for k in E_FIELDS+P_FIELDS} for kind in ('direct','teacher','reference')}|dict(meta=m,lane=info)
