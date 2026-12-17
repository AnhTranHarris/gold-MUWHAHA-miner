"""HFT09 peak, lifespan, action and rare-tail receiver.
Original signed frozen policies and separate book-specific teaching objectives.
No model fitting, policy promotion, or actual cash modification.
"""
from hft08_parent_memory_connection import *
import joblib,lightgbm as lgb
from sklearn.isotonic import IsotonicRegression
from sklearn.dummy import DummyClassifier
B9=D/'HFT09';P9={};N9={}
for loss in (False,True):
    dll=lib(W/'hft09_peak_loss.so' if loss else B9/'peak.so',{'peak':[P,I,P,P,P,P,I]+[P]*6})
    u=U8[loss,'progression']
    P9[loss]=namespace(B9/'run09.py',('scan','base','ridge','teach','features','labels','fit','predict','events','proposals','choose','replay'),('A','Y','LAT','TARGET','WINDOWS','WEIGHTS'),L=dll,U=u,V=V[loss],G=G8[False],heapq=heapq,collections=collections)
    p=P9[loss];N9[loss]=SimpleNamespace(**original_defs(B9/'renew09.py',('reg','binary','bp','predict','actionX','target','forecast','timed_choice','fullbook'),('DESC',),dict(np=np,lgb=lgb,DummyClassifier=DummyClassifier,IsotonicRegression=IsotonicRegression,P=p,U=u,A=p.A,TARGET=p.TARGET,WINDOWS=p.WINDOWS,WEIGHTS=p.WEIGHTS,heapq=heapq,collections=collections)))

def pin_nonlinear(month):
    # Original archive member hash, independently verified against frozen archive.
    name=f'nonlinear_{month}.joblib';pins={Path(n).name:h for h,n in (l.split(maxsplit=1) for l in (B9/'SHA256SUMS').read_text().splitlines() if l.strip())}
    assert sha(B9/name)==pins[name]
    return joblib.load(B9/name)

def cat(zs):return {k:ro(np.concatenate([z[k] for z in zs])) for k in zs[0]}

def endpoint_fill(base,ends):
    """Original fill arithmetic with independent observed endpoints for each path."""
    def fill(q,g,f,s,req):
        f=np.asarray(f);s=np.asarray(s);req=np.asarray(req);out=[]
        for i,(fi,si) in enumerate(zip(f,s)):
            end=ends[(int(fi),int(si))]
            out.append(base(q[:end],g[:end],f[i:i+1],s[i:i+1],req[i:i+1]))
        if not out:return (np.empty((0,3),'i4'),np.empty((0,3),bool),np.empty((0,3),'i4'),np.empty((0,3),'i8'),np.empty((0,3),bool))
        return tuple(np.concatenate([r[k] for r in out]) for k in range(5))
    return fill

class HFT9Receiver:
    def __init__(self,parent):
        self.parent=parent;self.hft=parent.parent.parent;self.q=parent.q;self.month=parent.month;self.bank=pin_bank(B9,f'model_{self.month}.npz');self.nonlinear=pin_nonlinear(self.month);self.packets={};self.lanes={}
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        a=self.parent.packet(j);p=a['p'];b=p['book'];s=p['s'];f=p['f'];q=self.q[:p['end']];pre=tuple(x[:len(q)] for x in self.parent.parent.pre);parent=a['parent'];strict=p['strict'];signed=P9[False];loss=P9[b==2];z,_=signed.events(q,pre,f,s,parent);pr,_=signed.proposals(q,pre,f,s,parent,strict)
        # Independent loss-oriented tier discovery, and the same original signed
        # proposal as a retrospective teaching anchor. No new order authority.
        obj,_=loss.events(q,pre,f,s,parent);op=loss.scan(q,pre,pr['f'],pr['s'],pr['j']) if b==2 else pr
        src=None;ep=int(f[0])+int(p['comparator'])+1
        if p['comparator']>0 and ep<p['end']:
            sq=self.q[:ep+1];sp=tuple(x[:len(sq)] for x in self.parent.parent.pre);src,_=loss.events(sq,sp,f,s,np.array([ep],'i4'),True)
        out=dict(p=p,parent=parent,strict=strict,signed=z,proposal=pr,objective=obj,objective_proposal=op,source=src);self.packets[j]=out;return out
    def _lane_reference(self,ps,*,bank=None,nonlinear=None,loss=False):
        f=np.concatenate([p['p']['f'] for p in ps]);s=np.concatenate([p['p']['s'] for p in ps]);parent=np.concatenate([p['parent'] for p in ps]);ends={}
        for p in ps:
            k=(int(p['p']['f'][0]),int(p['p']['s'][0]));e=p['p']['end'];assert k not in ends or ends[k]==e;ends[k]=e
        q=self.q[:max(ends.values())];g=self.hft.gap[:len(q)];u=SimpleNamespace(**vars(U8[loss,'progression']));fill=endpoint_fill(U8[False,'progression'].fill,ends)
        if loss:
            def objective_fill(*args):
                v,k,e,age,cov=fill(*args);return -v,k,e,age,cov
            u.fill=objective_fill
        else:u.fill=fill
        p=P9[loss];nl=N9[loss];replay=clone(p.replay,U=u);full=clone(nl.fullbook,U=u)
        def rows(kind):
            z=cat([a[kind] for a in ps]);ii=np.repeat(np.arange(len(ps),dtype='i4'),[len(a[kind]['f']) for a in ps]);return z,ii
        h,hi=rows('objective' if loss else 'signed');a=self.bank if bank is None else bank;nlbank=self.nonlinear if nonlinear is None else nonlinear;out={};memory=Counter();predictions=0
        for name in ('signed','proposal'):
            z,ii=rows(('objective' if name=='signed' else 'objective_proposal') if loss else name);p0,a0,t0=p.predict(z,a['tc'],a['co0'],a['ac0'],a['t0'],0);p1,a1,t1=p.predict(z,a['tc'],a['co1'],a['ac1'],a['t1'],1);predictions+=2*len(z['f'])
            specs=[('native',p0,a0,t0,.15,.15,0,0),('ledger',p1,a1,t1,.15,.15,0,0),('tail',p1,a1,t1,.15,.15,2,0),('high_target',p1,a1,t1,.15,.15,1,0),('actual',p1,a1,t1,.15,.15,2,1),('dual',p1,a1,t1,.15,.15,2,2),('calibrated',p1,a1,t1,*a['gate'],2,0)]
            for nm,pp,aa,tt,th,pr,mode,mem in specs:
                r,sel,st=replay(q,g,f,s,parent,z,ii,pp,aa,tt,float(th),float(pr),mode,mem);out[name+'_'+nm]=r;memory.update(activations=int(st[:2].sum()),adjustments=int(st[2:4].sum()))
            if name!='proposal':continue
            pp,aa,tt=nl.forecast(z,a['tc'],nlbank['models'],a);predictions+=len(z['f']);ng=nlbank['gate']
            for nm,v,ac,t,th,pr,mode in [('ridge',p1,a1,t1,.15,.15,0),('nonlinear',pp,aa,tt,.15,.15,0),('actual_full',pp,aa,tt,.15,.15,1),('dual_full',pp,aa,tt,.15,.15,2),('nl_cal',pp,aa,tt,*ng,0)]:
                r,sel,st=full(q,g,f,s,parent,z,ii,v,ac,t,h,hi,float(th),float(pr),mode) if mode else replay(q,g,f,s,parent,z,ii,v,ac,t,float(th),float(pr),2);out['nonlinear_'+nm]=r;memory.update(activations=int(st[:2].sum()),adjustments=int(st[2:4].sum()))
            ch=nl.timed_choice(z,pp,aa,tt,.15,.15);rr=parent.copy();rr[ii]=z['ar'][np.arange(len(ii)),ch];rr[ii[ch==0]]=parent[ii[ch==0]];out['nonlinear_timed']=rr
            r,sel,st=full(q,g,f,s,parent,z,ii,pp,aa,tt,h,hi,.15,.15,2,True);out['nonlinear_timed_dual']=r;memory.update(activations=int(st[:2].sum()),adjustments=int(st[2:4].sum()))
        return out,memory,predictions
    def connect(self):
        stats=Counter();books={}
        for lane in self.hft.lane_map:
            key=ast.literal_eval(lane['key']);b,s=lane['teacher'];ps=sorted([self.packet(j) for j in lane['paths']],key=lambda v:(int(v['p']['f'][0]),tuple(v['p']['meta']['identity'])));assert all((p['p']['book'],int(p['p']['s'][0]))==(b,s) for p in ps)
            if not ps:continue
            z=cat([p[k] for p in ps for k in ('objective','objective_proposal')]);v=books.setdefault(b,Counter());v.update(paths=len(ps),events=len(z['f']),peak_labels=int(z['known'].sum()),action_labels=int(z['ak'].sum()));out,mem,pred=self._lane_reference(ps);stats.update(origins=1,paths=len(ps),events=len(z['f']),peak_labels=int(z['known'].sum()),action_labels=int(z['ak'].sum()),policy_interfaces=len(out),reference_requests=sum(len(x) for x in out.values()),prediction_rows=pred,nonempty=int(len(z['f'])>0),memory_activations=mem['activations'],memory_adjustments=mem['adjustments']);self.lanes[key]=dict(paths=ps,teacher=(b,s),requests=out)
        return dict(stats,recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},fit_called=False,authority_changed=False)
    def fit_arguments(self,key,frontier_ms,prior=None):
        lane=self.lanes[key];b,s=lane['teacher'];ps=[v for v in lane['paths'] if self.q['t'][v['p']['ready']]<frontier_ms];out={}
        if not ps:return out
        p=P9[b==2];nl=N9[b==2];z=cat([v[k] for v in ps for k in ('objective','objective_proposal')]);tc=self.bank['tc'] if prior is None else prior;role='frozen-reference-signature-only' if prior is None else 'caller-supplied-book-prior'
        for kind in (0,1):out[f'ridge_{kind}']=DeferredCall.bind(p.fit,z,tc,kind,prior_role=role)
        src=[v for v in ps if v['source'] is not None]
        if src:
            zs=cat([v['source'] for v in src]);end=np.concatenate([np.full(len(v['source']['f']),int(v['p']['f'][0])+int(v['p']['comparator'])+1,'i4') for v in src]);fn=oriented_teacher(p.teach,B9/'run09.py','v',b==2);out['native_source_teacher']=DeferredCall.bind(fn,self.q[:np.searchsorted(self.q['t'],frontier_ms,side='left')],zs,end,prior_role='native-mature-comparator')
        X=p.features(z,tc,1);y=nl.target(z);Y,k=p.labels(z);u=(z['s']==s)&z['known'];xx=X[u];yy=y[u]
        # Same original side-specific nonlinear training calls. No invented
        # observations for censored Actual 30-second peak rows.
        if len(xx):
            for h in range(8):out[f'nonlinear_peak_{h}']=DeferredCall.bind(nl.binary,xx,yy[:,h],prior_role=role)
            out['nonlinear_peak_value']=DeferredCall.bind(nl.reg,xx,np.clip(z['y'][u,0],-15,20),prior_role=role);out['nonlinear_peak_time']=DeferredCall.bind(nl.reg,xx,z['y'][u,1],prior_role=role)
        ii,aa=np.where(k&(z['s']==s)[:,None]);ax=nl.actionX(X,ii,aa)
        if len(ii):out['nonlinear_action_value']=DeferredCall.bind(nl.reg,ax,Y[ii,aa,0],prior_role=role);out['nonlinear_action_tail']=DeferredCall.bind(nl.binary,ax,Y[ii,aa,2].astype('i1'),prior_role=role)
        return out
    def policy_lane(self,key,frontier_ms,bank,nonlinear):
        """Explicit book-specific prior required; frozen signed bank is reference-only.
        No policy can affect Actual execution through this interface."""
        if bank is None or nonlinear is None:raise ValueError('Explicit book-specific model bank and calibrated gates required')
        lane=self.lanes[key];b,_=lane['teacher'];ps=[v for v in lane['paths'] if self.q['t'][v['p']['ready']]<frontier_ms]
        if not ps:return {},Counter(),0
        return self._lane_reference(ps,bank=bank,nonlinear=nonlinear,loss=b==2)
    def calibration_arguments(self,key,frontier_ms,predictions,*,fit_cut_ms,cal_start_ms,cal_end_ms):
        """Original isotonic eligibility on caller-supplied out-of-fit probabilities.
        Keys identify native path and exact observation ordinal. Nothing is fitted.
        The original caller controls the chronological 70--82% calibration window."""
        if not fit_cut_ms<=cal_start_ms<cal_end_ms<=frontier_ms:raise ValueError('Invalid chronological calibration boundary')
        lane=self.lanes[key];b,s=lane['teacher'];nl=N9[b==2];rows=[];labels=[]
        for v in lane['paths']:
            if not self.q['t'][v['p']['ready']]<frontier_ms:continue
            identity=tuple(v['p']['meta']['identity'])
            for variant in ('objective','objective_proposal'):
                z=v[variant];yy=nl.target(z)
                for i,j in enumerate(z['j']):
                    fi=int(z['f'][i]);t=int(self.q['t'][fi]);k=(identity,variant,int(j))
                    if not (cal_start_ms<=t<cal_end_ms-32000 and z['known'][i] and int(z['s'][i])==s):continue
                    if k not in predictions:raise ValueError('Missing out-of-fit forecast for eligible calibration observation')
                    p=np.asarray(predictions[k],dtype='f4')
                    if p.shape!=(8,) or not np.isfinite(p).all() or np.any((p<0)|(p>1)):raise ValueError('Invalid calibration probabilities')
                    rows.append(p);labels.append(yy[i])
        out={};pr=np.asarray(rows,dtype='f4').reshape(-1,8);yy=np.asarray(labels,dtype='i1').reshape(-1,8)
        for h in range(8):
            p=pr[:,h];y=yy[:,h];ok=len(p)>=100 and len(np.unique(p))>=5 and y.sum()>=10 and (1-y).sum()>=10
            if ok:out[f'isotonic_peak_{h}']=DeferredCall.bind(IsotonicRegression(out_of_bounds='clip').fit,p,y,prior_role='caller-supplied-out-of-fit-calibration')
        return out
    def fit(self,*a,**k):raise PermissionError('Training disabled')
