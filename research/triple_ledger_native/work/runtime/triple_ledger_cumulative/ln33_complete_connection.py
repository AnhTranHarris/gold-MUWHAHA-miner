"""LN33 fixed-entry virtual ledger, original complete reference policy and
book-specific deferred learner. Adverse counterpart is separately identified;
no frozen profit model is applied to adverse features. No account cash update.
"""
import ast,tempfile
from pathlib import Path
import numpy as np,pandas as pd
from ln26_29_connection import W,R,D,func,run,predict,js
from ln32_complete_connection import job,DAY

class LN33Receiver:
    def __init__(self,parent,base,uv,journal=None):
        self.parent=parent;self.q=parent.q;self.month=parent.front.month;self.journal=journal
        a,p=parent.parent_expert;self.t,self.f=a['t'],a['f'];self.base=np.asarray(base,'f4');self.uv=np.asarray(uv,'f4')
        self.routes={k:v['source'] for k,v in parent.lanes.items()};self.streams={};self.books={};self.policies={};self.reference=None
    def connect(self):
        q,t,f,uv=self.q,self.t,self.f,self.uv
        settings=js(D('LN31')/'uncertain_selected.json');ab=pd.read_csv(D('LN31')/'uncertain_ablation.csv',float_precision='round_trip');th=ab[ab.weight==1].threshold.unique();assert len(th)==1
        v=uv/np.float32(settings['state_scale']);admit=func('LN30','research.py','admit',jit=True);ix=admit(t,v.max(1),float(th[0]),1500);side=np.where(v[:,0]>=v[:,1],1,-1)
        anchors=np.empty(len(ix),dtype=[('t','<i8'),('side','<i4')]);anchors['t']=f[ix];anchors['side']=side[ix];assert len(np.unique(anchors['t']))==len(anchors)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);q.tofile(root/'q.bin');anchors.tofile(root/'a.bin');t.astype('i8').tofile(root/'t.bin')
            z=run('ln_later_replay',[root/'q.bin',root/'a.bin',root/'t.bin',root/'log.csv'],np.dtype('f4')).reshape(len(t),96);self.closed=pd.read_csv(root/'log.csv')
            adverse=run('ln_later_adverse',[root/'q.bin',root/'a.bin',root/'t.bin',root/'adverse.csv'],np.dtype('f4')).reshape(len(t),96);self.loss=pd.read_csv(root/'adverse.csv')
        assert np.array_equal(self.loss.ordinal,self.closed.ordinal) and np.array_equal(self.loss.ready,self.closed.ready) and np.array_equal(self.loss.valid,self.closed.valid)
        valid=self.loss[(self.loss.valid==1)&(self.loss.ready>0)]
        # Both paths use identical fixed entry ordinals and original horizon.
        # Actual settlement remains owned exclusively by the admission journal.
        self.x=np.column_stack([self.base,uv,z]).astype('f4');self.loss_x=np.column_stack([self.base,uv,adverse]).astype('f4')
        self.fixed=np.column_stack([predict(D('LN33')/f'fixed{s}.txt',self.x) for s in range(2)]).astype('f4')
        self.streams={'LN33_shadow':(t,f,z,np.zeros((len(t),0),'f4')),'LN33_fixed':(t,f,self.x,self.fixed)};self.adverse_stream=(t,f,adverse)
        cfg=js(D('LN33')/'integrated_settings.json');pol=pd.read_csv(D('LN33')/'integrated.csv',float_precision='round_trip')
        for mix,g in pol.groupby('mix',sort=False):
            th=g.threshold.unique();assert len(th)==1
            v=(1-mix)*uv/cfg['parent_scale']+mix*self.fixed/cfg['fixed_scale'];k=admit(t,v.max(1),float(th[0]),cfg['cooldown_ms']);self.policies[float(mix)]=dict(t=t[k],f=f[k],side=np.where(v[k,0]>=v[k,1],1,-1),score=v[k].max(1),reference_only=True)
        self.cal=func('LN30','research.py','cal',dict(DAY=DAY))(t,f)
        if self.journal is not None:
            for b in range(3):
                y,near,known,ready=self.journal.labels(b,t,f);self.books[b]=dict(y=y,known=known,ready=ready,near=near)
        return dict(original_policy_variants=len(self.policies),original_selector_heads=2,recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),direct_anchors=len(anchors),ln33_closed=len(self.closed),ln33_valid=len(valid),adverse_valid=len(valid),adverse_coordinates=96,adverse_path_records=2*len(valid),adverse_deliveries=0,native_book_labels={str(b):int(v['known'].sum()) for b,v in self.books.items()},native_negative_labels={str(b):int((v['known']&~v['y']).sum()) for b,v in self.books.items()},fit_called=False,authority_changed=False,virtual_cash_not_actual=True)
    def read(self,key,cutoff):
        b,s=self.routes[key];z=self.books[b];v=z['known'][:,s]&(z['ready'][:,s]<cutoff)
        return dict(features=(self.loss_x if b==2 else self.x)[v],labels=z['y'][v,s],maturity=z['ready'][v,s],source_book=b,source_side=s,adverse_counterpart=b==2,fit_allowed=False)
    def attach_original_reference(self,refs):
        # Same original target labels as LN31/LN32, separate from native books.
        from ln32_complete_connection import LN32Receiver
        return LN32Receiver.attach_original_reference(self,refs)

def prepare_learning(receivers,book,cutoff):
    rr=sorted(receivers,key=lambda r:r.month)
    if not rr or any(r.month not in range(5,10) for r in rr) or len({r.month for r in rr})!=len(rr):raise ValueError('original LN33 May–Sep distinct month inputs required')
    tree=ast.parse((R/'LN33'/'integrate.py').read_text());node=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cfg' for t in n.targets));cfg={k.arg:ast.literal_eval(k.value) for k in node.keywords}
    rng=np.random.default_rng(3302);data=[[],[]];cal=[]
    for r in rr:
        z=r.reference if book is None else r.books[book];pr=np.where(z['y'].any(1),.65,.15);ix=(~r.cal)&(rng.random(len(r.t))<pr);x=r.loss_x if book==2 else r.x
        for d in range(2):
            k=ix&z['known'][:,d]&(z['ready'][:,d]<cutoff);data[d].append((x[k],z['y'][k,d],1/pr[k],z['ready'][k,d]))
        cal.append(dict(month=r.month,t=r.t,f=r.f,cal=r.cal,base=r.uv,labels=z,refs=r.reference['refs'] if book is None else r.journal.references(book)))
    return dict(selectors={d:job(*[np.concatenate(v) for v in zip(*data[d])],cfg,40) for d in range(2)},calibration_inputs=cal,calibration_callable=calibrate_original,source_book=book,adverse_counterpart=book==2,full_source_month_set=tuple(r.month for r in rr)==tuple(range(5,10)),fit_allowed=False)

def calibrate_original(batches,forecasts):
    """Original integrate.py 99th-percentile scaling, 22 bisections,
    four original blend arms. Deferred; never executed during connection."""
    if tuple(b['month'] for b in batches)!=tuple(range(5,10)) or len(forecasts)!=len(batches):raise ValueError('original five-month calibration population required')
    c=[b['cal']&b['labels']['known'].all(1) for b in batches]
    if any(not v.any() for v in c):raise ValueError('no mature calibration evidence')
    ps=np.quantile(np.concatenate([b['base'][k].ravel() for b,k in zip(batches,c)]),.99);vs=np.quantile(np.concatenate([v[k].ravel() for v,k in zip(forecasts,c)]),.99)
    if not np.isfinite(ps) or not np.isfinite(vs) or min(ps,vs)<=0:raise ValueError('unsupported scale')
    cap=sum(int((b['refs'][:,2]//DAY%5==0).sum()) for b in batches);admit=func('LN30','research.py','admit',jit=True);thresh={}
    for mix in (0.,.25,.5,1.):
        zz=[(1-mix)*b['base']/ps+mix*v/vs for b,v in zip(batches,forecasts)];lo=0.;hi=max(z.max() for z in zz)
        for _ in range(22):
            th=(lo+hi)/2;n=sum(len(admit(b['t'][k],z[k].max(1),th,1500)) for b,z,k in zip(batches,zz,c));lo,hi=(th,hi) if n>cap else (lo,th)
        thresh[mix]=float(hi)
    return dict(parent_scale=float(ps),fixed_scale=float(vs),calibration_cap=cap,thresholds=thresh,authority_changed=False)
