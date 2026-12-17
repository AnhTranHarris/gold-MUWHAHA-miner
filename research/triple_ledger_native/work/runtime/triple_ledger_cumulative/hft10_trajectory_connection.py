"""HFT10 trajectory, paired action and hurdle learner receiver.
Original source functions are loaded without executing module-level training or I/O.
Reference banks remain signed historical challengers, never native fitted banks.
"""
from hft09_learner_connection import *
from functools import partial
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.preprocessing import StandardScaler
import hashlib

B10=D/'HFT10'
PINS={n.strip():h for h,n in (line.split(maxsplit=1) for line in (B10/'SHA256SUMS').read_text().splitlines() if line.strip())}

def pinned(name):
    p=B10/name
    if sha(p)!=PINS[name]:raise ValueError(f'Original HFT10 member mismatch: {name}')
    return p

for name in ('trajectory.cpp','run10.py','refine10.py','cost10.py'):pinned(name)
L10=lib(B10/'trajectory.so',{'trajectory':[P,P,P,P,I,P]})
def source_namespace(path,names,constants,**kw):
    return SimpleNamespace(**original_defs(path,names,constants,dict(np=np,C=C,ptr=ptr,I=I,**kw)))
J10={};H10={};C10={}
for loss in (False,True):
    p=P9[loss];u=U8[loss,'progression'];env=dict(P=p,U=u,L=L10,A=p.A,TARGET=p.TARGET,LAT=p.LAT,WINDOWS=p.WINDOWS,WEIGHTS=p.WEIGHTS,heapq=heapq,collections=collections)
    J10[loss]=source_namespace(B10/'run10.py',('geom','pack','cat','take','near','predict','replay'),('W',),**env)
    H10[loss]=source_namespace(B10/'refine10.py',('wquant','distribution','make_scores','replay'),(),J=J10[loss],**env)
    C10[loss]=source_namespace(B10/'cost10.py',('descriptors','forecast','fit'),('DESC',),J=J10[loss],H=H10[loss],D=B10,joblib=joblib,StandardScaler=StandardScaler,Ridge=Ridge,LogisticRegression=LogisticRegression,**env)

# Original cost10.fit contains two nested loops over source schedule and side.
# The per-side mathematical body is unchanged; bind one independent recipient
# rather than inserting fake rows for the unavailable opposite specialist.
def source_group_fit():
    root=ast.parse((B10/'cost10.py').read_text());f=next(n for n in root.body if isinstance(n,ast.FunctionDef) and n.name=='fit')
    outer=next(n for n in f.body if isinstance(n,ast.For));inner=next(n for n in outer.body if isinstance(n,ast.For))
    assert ast.unparse(outer.target)=='ci' and ast.unparse(inner.target)=='side'
    fun=ast.parse('def fit_group(a,ci,side):\n out={}\n return out[ci,side]').body[0]
    fun.body[1:1]=inner.body
    env=dict(np=np,StandardScaler=StandardScaler,Ridge=Ridge,LogisticRegression=LogisticRegression)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fun],type_ignores=[])),str(B10/'cost10.py'),'exec'),env)
    return env['fit_group']
FIT_GROUP=source_group_fit()

def archive_bank(month):
    j=J10[False]
    def load(name):
        with np.load(pinned(name),allow_pickle=False) as z:return {k:ro(z[k]) for k in z.files}
    teacher=load(f'teacher_{month-1}.npz');history=[];narrow=[];matched=[]
    for m in range(2,month):
        for prefix in ('actual','transfer_actual','new_actual'):
            name=f'{prefix}_{m}.npz'
            if name in PINS:
                r=load(name);history.append(r)
                if prefix=='actual':narrow.append(r)
                if prefix!='new_actual':matched.append(r)
    book=j.cat(history) if history else None
    # Source geometry repetition 1 used only prior original R99 proposals.
    basic=j.cat(narrow) if narrow else {k:v[:0] for k,v in teacher.items() if k!='recorded'}
    models=joblib.load(pinned(f'cost_model_{month}.joblib')) if month>2 else {}
    return basic,j.cat(matched) if matched else None,book,teacher,models

class HFT10Receiver:
    def __init__(self,parent,complete=False):
        self.parent=parent;self.q=parent.q;self.month=parent.month;self.complete=bool(complete);self.cutoff=int(self.q['t'][-1])+1
        self.packets={};self.lanes={};self.bank=archive_bank(self.month)
    def packet(self,i):
        if i in self.packets:return self.packets[i]
        a=self.parent.packet(i);p=a['p'];b=p['book'];q=self.q[:p['end']];signed=a['proposal'];z=a['objective_proposal'];j=J10[b==2]
        # Native schedule is the protected R99 broad route (source ci=0), not
        # an artificial copy of R64/R61/R120. Record every distinct path identity.
        ix=np.full(len(z['f']),i,'i4');packed=j.pack(q,z,0,ix)
        assert packed['X'].shape==(len(ix),113)
        src=a['source'];teacher=None
        if src is not None and len(src['f']):
            end=int(p['f'][0])+int(p['comparator'])+1
            sq=self.q[:end+1];teacher=j.pack(sq,src,-1,np.full(len(src['f']),i,'i4'))
            recorded=np.where(src['s']==0,sq['b'][end]-sq['a'][src['f']]-2,sq['b'][src['f']]-sq['a'][end]-2)/100.
            teacher['recorded']=-recorded if b==2 else recorded
            teacher=j.take(teacher,(teacher['recorded']>0)&teacher['known'])
        out=dict(p=p,z=z,signed=signed,packed=packed,teacher=teacher,parent=a['parent'],strict=a['strict']);self.packets[i]=out;return out
    def reference(self,ps):
        """Original signed frozen challengers, on bounded native proposals.
        No independent Loss forecasts are inferred from these signed priors."""
        if not ps:return {},0,0
        z=cat([p['signed'] for p in ps]);ii=np.repeat(np.arange(len(ps),dtype='i4'),[len(p['signed']['f']) for p in ps]);pa=np.concatenate([p['parent'] for p in ps]);st=np.concatenate([p['strict'] for p in ps]);q=self.q[:max(p['p']['end'] for p in ps)];g=self.parent.hft.gap[:len(q)]
        ends={(int(p['p']['f'][0]),int(p['p']['s'][0])):p['p']['end'] for p in ps}
        u=SimpleNamespace(**vars(U8[False,'progression']));u.fill=endpoint_fill(u.fill,ends)
        j=J10[False];h=H10[False];c=C10[False];basic,matched,book,teacher,models=self.bank;bank=self.parent.bank
        x=j.geom(q,z);p,ac,t=P9[False].predict(z,bank['tc'],bank['co1'],bank['ac1'],bank['t1'],1);out={};n=0
        r0=clone(j.replay,U=u,GAP=g);r1=clone(h.replay,U=u)
        for variant in range(3):
            sc,pr,loss,risk,support,srcpeak,actualmean=j.predict(z,x,basic,teacher,p,ac,variant)
            for mode in ([0,1,2] if variant==1 else [0]):
                rr,sel,stats=r0(q,z,ii,pa,st,sc,pr,loss,.15,.15,mode);out[f'geometry{variant}_mem{mode}']=rr;n+=int(stats[:2].sum())
        # Matched/transfer use prior actual+transfer; the separate fresh/hurdle
        # prior also includes the original earlier-month fresh proposal bank.
        # Original source populations stay distinct; only source ci=0 is native.
        d=h.distribution(z,x,matched,teacher,p,ac,0)
        for variant in range(4):
            sc=h.make_scores(z,p,ac,d,variant)
            for mode in ([0,1,2] if variant==2 else [0]):
                rr,sel,stats=r1(q,g,z,ii,pa,d,sc,mode=mode);out[f'paired{variant}_mem{mode}']=rr;n+=int(stats[:2].sum())
        d=h.distribution(z,x,book,teacher,p,ac,0)
        loss,gain,pl,pg=c.forecast(z,p,ac,d,models,0);d2=dict(d,loss=loss,gain=gain,cash=gain-loss)
        for name,dd,var in [('paired',d,0),('hurdle',d2,0),('hurdle_source',d2,2),('hurdle_blend',dict(d2,cash=.5*d['cash']+.5*d2['cash'],loss=.5*d['loss']+.5*loss),0)]:
            sc=h.make_scores(z,p,ac,dd,var);rr,sel,stats=r1(q,g,z,ii,pa,dd,sc);out[name]=rr;n+=int(stats[:2].sum())
        return out,len(z['f']),n
    def connect(self):
        stats=Counter();bybook={}
        for l in self.parent.hft.lane_map:
            key=ast.literal_eval(l['key']);b,s=l['teacher'];ps=sorted([self.packet(i) for i in l['paths']],key=lambda a:(int(a['p']['f'][0]),tuple(a['p']['meta']['identity'])))
            assert all((p['p']['book'],p['p']['side'])==(b,s) for p in ps)
            if not ps:continue
            z=cat([p['z'] for p in ps]);data=J10[b==2].cat([p['packed'] for p in ps]);source=[p['teacher'] for p in ps if p['teacher'] is not None];teacher=J10[b==2].cat(source) if source else dict({k:v[:0] for k,v in data.items()},recorded=np.empty(0))
            # Source-native signed proposal witnesses for all recipient roles;
            # book objectives and source teacher remain independently keyed.
            ref,n,mem=self.reference(ps);known=data['ak']&data['ak'][:,0:1];known[:,0]=False
            entry=dict(paths=ps,z=z,packed=data,teacher=teacher,teacher_role=(b,s),reference=ref,parent=np.concatenate([p['parent'] for p in ps]),strict=np.concatenate([p['strict'] for p in ps]),fill=np.concatenate([p['p']['f'] for p in ps]),side=np.concatenate([p['p']['s'] for p in ps]),ends=np.asarray([p['p']['end'] for p in ps],'i4'),proposal_index=np.repeat(np.arange(len(ps),dtype='i4'),[len(p['z']['f']) for p in ps]),ready=np.repeat([int(self.q['t'][p['p']['ready']]) for p in ps],[len(p['z']['f']) for p in ps]))
            self.lanes[key]=entry
            v=bybook.setdefault(b,Counter());v.update(paths=len(ps),proposals=len(z['f']),known_action_pairs=int(known.sum()),source_teacher_rows=len(teacher['X']))
            stats.update(origins=1,paths=len(ps),proposals=len(z['f']),known_action_pairs=int(known.sum()),source_teacher_rows=len(teacher['X']),reference_policy_interfaces=len(ref),reference_requests=sum(len(x) for x in ref.values()),reference_proposals=n,reference_memory_releases=mem)
        return dict(stats,recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in bybook.items()},original_source_members=len(PINS),fitting_authorized=False,fit_called=False,authority_changed=False,complete_native_month=self.complete)
    def attach_january(self,path,expected_sha256):
        if self.month!=2:raise ValueError('original January teacher belongs to February')
        self.january_history=(Path(path),expected_sha256)
    def earlier_source_teacher(self,key,prior):
        # Only the original immediately preceding teacher month; no change to
        # frozen signed reference banks or order authority.
        if hasattr(self,'prior_history') and self.month-1 in self.prior_history.refs:
            return self.prior_history.source_teacher(key)
        if self.month==2 and hasattr(self,'january_history'):
            from hft10_january_teacher_connection import load_january
            return load_january(self.january_history[0],key,self.january_history[1],self.month,int(self.q['t'][0]))
        return prior['source_teacher']
    def prepare_cost(self,key,prior):
        """Deferred input preparation with *independent earlier* predictions.
        Prior must carry the exact recipient key and original chronological domain.
        No use of signed frozen diagnostics as independent book coefficients."""
        a=self.lanes[key];b,s=a['teacher_role'];z=a['z'];d=a['packed'];j=J10[b==2];h=H10[b==2];c=C10[b==2];p=P9[b==2]
        if prior['lane']!=key or prior['domain']!='independent_hft10' or prior['month']>=self.month or prior['fit_through_ms']>=int(self.q['t'][0]):raise ValueError('independent earlier book bank required')
        if not self.complete:raise ValueError('full native month required for fit preparation')
        bank=prior['peak_bank'];pp,ac,t=p.predict(z,bank['tc'],bank['co1'],bank['ac1'],bank['t1'],1)
        dd=h.distribution(z,d['X'],prior['proposal_book'],self.earlier_source_teacher(key,prior),pp,ac,0);x=c.descriptors(z,pp,ac,dd);k=d['ak']&d['ak'][:,0:1];k[:,0]=False;k&=(a['ready']<self.cutoff)[:,None]
        return dict(X=x[k],y=d['d'][k],side=np.broadcast_to(z['s'][:,None],k.shape)[k],ci=np.zeros(int(k.sum()),'i1'),lane=key,month=self.month,complete=True,reference_only=False,ready=np.broadcast_to(a['ready'][:,None],k.shape)[k])
    def fit_arguments(self,key,hist,ci):
        """Exact original per-group hurdle fit body; cannot execute it here."""
        _,s=self.lanes[key]['teacher_role'];assert ci in range(4)
        if [v['month'] for v in hist]!=list(range(2,self.month)) or not hist or any(v['lane']!=key or not v['complete'] or v['reference_only'] for v in hist):raise ValueError('complete original expanding prior-month input history required')
        a=J10[False].cat([{k:v[k] for k in ('X','y','side','ci')} for v in hist]);assert np.all(a['side']==s)
        if not len(a['y']):raise ValueError('original learner has no eligible paired target')
        if any(np.any(v['ready']>=self.q['t'][0]) for v in hist):raise ValueError('unmatured previous-month targets')
        return DeferredCall.bind(FIT_GROUP,a,ci,s,prior_role='independent-earlier-book')
    def _check_prior(self,key,prior):
        if prior['lane']!=key or prior['domain']!='independent_hft10' or prior['month']>=self.month or prior['fit_through_ms']>=int(self.q['t'][0]):raise ValueError('independent earlier book bank required')
    def _endpoint_provider(self,a,loss):
        ends={(int(f),int(s)):int(e) for f,s,e in zip(a['fill'],a['side'],a['ends'])}
        signed=endpoint_fill(U8[False,'progression'].fill,ends)
        def fill(q,g,f,s,r):
            v,k,e,age,cov=signed(q,g,f,s,r);return (-v if loss else v),k,e,age,cov
        u=SimpleNamespace(**vars(U8[loss,'progression']));u.fill=fill;return u
    def policy_lane(self,key,prior):
        """Original native-book research inference and chronological memory.
        Caller supplies earlier independent priors; outputs are research requests only.
        """
        self._check_prior(key,prior);a=self.lanes[key];b,s=a['teacher_role'];z=a['z'];loss=b==2;j=J10[loss];h=H10[loss];c=C10[loss];p=P9[loss];pa=a['parent'];st=a['strict'];ii=a['proposal_index'];q=self.q[:max(a['ends'])];g=gaps(q);u=self._endpoint_provider(a,loss);bank=prior['peak_bank'];pp,ac,t=p.predict(z,bank['tc'],bank['co1'],bank['ac1'],bank['t1'],1);X=a['packed']['X'];book=prior['proposal_book'];teacher=self.earlier_source_teacher(key,prior);basic=prior['geometry_book'];out={}
        r0=clone(j.replay,U=u,GAP=g);r1=clone(h.replay,U=u)
        for var in range(3):
            sc,pr,l,risk,support,srcpeak,amean=j.predict(z,X,basic,teacher,pp,ac,var)
            for mode in ([0,1,2] if var==1 else [0]):out[f'geometry{var}_mem{mode}']=r0(q,z,ii,pa,st,sc,pr,l,.15,.15,mode)
        d=h.distribution(z,X,prior['matched_book'],teacher,pp,ac,0)
        for var in range(4):
            sc=h.make_scores(z,pp,ac,d,var)
            for mode in ([0,1,2] if var==2 else [0]):out[f'paired{var}_mem{mode}']=r1(q,g,z,ii,pa,d,sc,mode=mode)
        d=h.distribution(z,X,book,teacher,pp,ac,0);l,gn,pl,pg=c.forecast(z,pp,ac,d,prior['hurdle_bank'],0);d2=dict(d,loss=l,gain=gn,cash=gn-l)
        for name,dd,var in [('paired',d,0),('hurdle',d2,0),('hurdle_source',d2,2),('hurdle_blend',dict(d2,cash=.5*d['cash']+.5*d2['cash'],loss=.5*d['loss']+.5*l),0)]:out[name]=r1(q,g,z,ii,pa,dd,h.make_scores(z,pp,ac,dd,var))
        return dict(requests=out,research_only=True,authority_changed=False)
    def grade_lane(self,key,req,sel,stats,name):
        a=self.lanes[key];loss=a['teacher_role'][0]==2;u=self._endpoint_provider(a,loss);q=self.q[:max(a['ends'])];g=gaps(q)
        u.report=original_defs(B8/'run08.py',('report',),(),dict(np=np,fill=u.fill,LAT=U8[loss,'progression'].LAT))['report']
        score=original_defs(B9/'run09.py',('score',),(),dict(np=np,U=u))['score']
        return score(q,g,a['fill'],a['side'],a['strict'],a['parent'],req,sel,name,stats)
    @classmethod
    def reopen(cls,path,q,expected_sha256):
        if sha(Path(path))!=expected_sha256:raise ValueError('native history checksum mismatch')
        with np.load(path,allow_pickle=False) as data:meta=json.loads(str(data['meta']))
        q=q[:meta['quote_count']]
        if hashlib.sha256(memoryview(q)).hexdigest()!=meta['quote_sha256']:raise ValueError('native quote prefix mismatch')
        obj=cls.__new__(cls);obj.parent=None;obj.q=q;obj.month=meta['month'];obj.complete=meta['complete_history'];obj.cutoff=meta['cutoff_ms'];obj.packets={};obj.lanes={ast.literal_eval(row['key']):load_history(path,ast.literal_eval(row['key'])) for row in meta['lanes']};obj.bank=None
        return obj
    def interfaces(self,key):
        b,s=self.lanes[key]['teacher_role'];j=J10[b==2];h=H10[b==2];c=C10[b==2]
        out=dict(trajectory=j.geom,pack=j.pack,neighbor=j.near,geometry_predict=j.predict,geometry_memory=j.replay,paired_distribution=h.distribution,paired_scores=h.make_scores,paired_memory=h.replay,hurdle_inputs=partial(self.prepare_cost,key),hurdle_fit=partial(self.fit_arguments,key),hurdle_predict=c.forecast,policy_lane=partial(self.policy_lane,key),source_grade=partial(self.grade_lane,key))
        if hasattr(self,'prior_history'):
            out.update(previous_source_teacher=partial(self.prior_history.source_teacher,key),prior_broad_proposals=partial(self.prior_history.broad_proposals,key))
        return out
    def publish(self,path):
        meta=dict(month=self.month,complete_history=self.complete,cutoff_ms=self.cutoff,quote_count=len(self.q),quote_sha256=hashlib.sha256(memoryview(self.q)).hexdigest(),lanes=[],fit_called=False,authority_changed=False);out={}
        for i,(key,lane) in enumerate(self.lanes.items()):
            meta['lanes'].append(dict(key=repr(key),teacher_role=list(lane['teacher_role']),fields={k:list(lane[k]) for k in ('z','packed','teacher')},path_identity=[p['p']['meta']['identity'] for p in lane['paths']],path_end=[p['p']['end'] for p in lane['paths']]))
            for kind in ('z','packed','teacher'):
                for k,v in lane[kind].items():out[f'{i}_{kind}_{k}']=np.asarray(v)
            for field in ('ready','parent','strict','fill','side','ends','proposal_index'):out[f'{i}_{field}']=lane[field]
        out['meta']=np.asarray(json.dumps(meta));np.savez(path,**out)
        return dict(history_lanes=len(self.lanes),history_rows=sum(len(a['packed']['X']) for a in self.lanes.values()),complete_month=self.complete)
    def fit(self,*args,**kwargs):raise PermissionError('Training disabled')

def load_history(path,key):
    with np.load(path,allow_pickle=False) as a:
        m=json.loads(str(a['meta']));i=next(i for i,v in enumerate(m['lanes']) if ast.literal_eval(v['key'])==key);info=m['lanes'][i]
        return {kind:{k:a[f'{i}_{kind}_{k}'] for k in fields} for kind,fields in info['fields'].items()}|{field:a[f'{i}_{field}'] for field in ('ready','parent','strict','fill','side','ends','proposal_index')}|dict(meta=m,lane=info,teacher_role=tuple(info['teacher_role']))
