"""4D surface forecast, event request, signed target and original grading consumer.
The source scanner witnesses membership; all native feature/settlement values
are supplied by the event journal. Virtual endpoints are never native orders.
"""
from collections import Counter
from inspect import signature
from types import FunctionType,SimpleNamespace,MappingProxyType
import numpy as np
from h06r4d_event_connection import SurfaceEvent,W,D,E,F,S,H,L,K,HS,LS,NA,INF,MODES,ROLES,STRESSES,ptr,NAMES,choices
from h06r4d_source import grid,h,sample,immutable_npz
from h06r4c_pretraining import ro,O,scan as grid_scan
from h06r4d_native_state import SurfaceState,validate_state,GATES,full_frontier,Identity,lane_teacher

def request_from_events(q,f,r,o,events):
    """Use observed selections; resolve veto deadline at the first later quote."""
    req={'reference_4C':int(r)}
    for i,n in enumerate(NAMES):
        v=int(r)
        for j,ch in events:
            if (r<=0 or o[j]<r) and ch[i,0]:v=int(o[j]);break
        else:
            for j,ch in events:
                if o[j]!=r:continue
                b=int(ch[i,1])
                if b>=0:
                    target=q['t'][f+o[j]]+HS[b];rr=int(np.searchsorted(q['t'],target))-f
                    v=min([rr]+[int(o[k]) for k,other in events if r<o[k]<=rr and other[i,2]])
                break
        req[n]=v
    return req

def original_requests(q,f,r,d,pred,gates,events):
    got=request_from_events(q,f,r,d[1][0],events)
    for name in NAMES:
        key=name.removeprefix('shadow_');m,role=key.split('_',1);t=25 if name.startswith('shadow_') else gates.get(key,1e9)
        expected=r if m not in pred or t>=1e8 else int(E['policy'](q,np.array([f],'i4'),np.array([r],'i4'),d,*pred[m],role,t)[0])
        assert got[name]==expected,(f,r,name,got[name],expected)
    return got

def grade_path(live,p,req):
    f,side,r,ready=p['fill'],p['side'],p['r'],p['ready'];out=[]
    for lat in STRESSES:
        if req==r and lat in (0,250,1000):
            j=(0,250,1000).index(lat);g=p['reference'];v,k,ex=int(g['cash'][0,j]),bool(g['known'][0,j]),int(g['exit'][0,j])
        elif req==r and p['book']!=0:
            # The virtual comparator is the same strict endpoint at each stress.
            g=p['reference'];v,k,ex=int(g['cash'][0,0]),bool(g['known'][0,0]),int(g['exit'][0,0])
        else:
            vv,kk,ee=h.grade(live.q,live.gap,np.array([f],'i4'),np.array([side],'i1'),np.array([req],'i4'),lat);v,k,ex=int(vv[0]),bool(kk[0]),int(ee[0])
        assert not k or f<ex<=ready,(f,req,lat,ex,ready)
        out.append((v if k else 0,k,ex if k else -1))
    return tuple(out)

def grade_arrays(rows,li,sign=1):
    return np.array([sign*v[li][0] for v in rows],'i8'),np.array([v[li][1] for v in rows],bool),np.array([v[li][2] for v in rows],'i4')

def metric(live,f,s,r,req,rows,base,li,sign=1):
    """Original 4D metrics and original 4A score consume native grade witnesses."""
    a,b=grade_arrays(rows,li,sign),grade_arrays(base,li,sign);w=iter((a,b));score=FunctionType(O['score'].__code__,dict(np=np,h=SimpleNamespace(grade=lambda *args:next(w))),O['score'].__name__)
    w2=iter((b,a));fn=FunctionType(E['metrics'].__code__,dict(np=np,a=SimpleNamespace(score=score),h=SimpleNamespace(grade=lambda *args:next(w2))),E['metrics'].__name__)
    return fn(live.q,live.gap,f,s,r,req,STRESSES[li])

class SurfaceReceiver:
    def __init__(self,parent,live):
        self.parent=parent;self.live=live;self.cache={};self.stats=Counter();self.rows=[];self.forecast_rows=[];self.atlas_rows=[];self.native_rows=[];self._source_calendar=None
        assert live.surface_rows is not None,'verify horizon journal before mature reads'
        ps=[(ident,p) for ident,p in parent.cache.items() if p is not None];self.stats['unavailable_paths']=len(parent.cache)-len(ps)
        e=grid.make(ptr(live.q),len(live.q));assert e
        try:
            for start in range(0,len(ps),128):
                block=ps[start:start+128];f=np.array([p['fill'] for _,p in block],'i4');s=np.array([p['side'] for _,p in block],'i1');r=np.array([p['requests']['reference'][0] for _,p in block],'i4');x,o,g,*_=grid_scan(e,f,s,r,False)
                for j,(ident,p0) in enumerate(block):self._capture(ident,p0,x[j:j+1],o[j:j+1],g[j:j+1])
        finally:grid.destroy(e)
    def _capture(self,ident,p0,x0,o0,g0):
        live=self.live;trade,book,side=ident;f=p0['fill'];r=int(p0['requests']['reference'][0]);ready=int(p0['ready']);assert ready<live.cutoff
        x=x0.copy();o=o0.copy();g=g0.copy();mark=np.full(o.shape,NA,'i4');y=np.full((*o.shape,H,L),NA,'i4');mn=y.copy();mx=y.copy();el=np.zeros(y.shape,'i1');events=[];native_events={};pred={};native_pred={};actual_censored=[]
        for i in np.flatnonzero(o[0]>0):
            j=int(f+o[0,i]);key=(trade,side,j);ev=live.events[key];np.testing.assert_array_equal(x[0,i],ev['x']);assert g[0,i]==ev['g'];assert j<ready
            # Actual timer has no order request: cannot pretend a later event was
            # an Actual observation. For explicit requests, later events may
            # only resolve the separate hypothetical continuation policy.
            actual_eligible=book!=0 or ev['actual_open'] or bool(ev['flags']&4)
            if book==0 and not actual_eligible and r<=0:
                x[0,i]=0;o[0,i]=-1;g[0,i]=-1;self.stats['timer_censored_landmarks']+=1;continue
            if not actual_eligible:actual_censored.append(int(i))
            mark[0,i]=ev['mark'];y[0,i],mn[0,i],el[0,i],mx[0,i]=live.labels(key,ready)
            pp,ch=live.surface_events[key];events.append((int(i),ch))
            for m,(a,b) in pp.items():
                if m not in pred:pred[m]=(np.zeros((*o.shape,H,L,K),'f4'),np.full((*o.shape,L),-1e4,'f4'))
                pred[m][0][0,i]=a[0,0];pred[m][1][0,i]=b[0,0]
            for key2,(pp,ch) in ev.get('surface_native',{}).items():
                if live.surface_states[key2].identity.teacher!=(book,side):continue
                native_events.setdefault(key2,[]).append((int(i),ch));dest=native_pred.setdefault(key2,{})
                for m,(a,b) in pp.items():
                    if m not in dest:dest[m]=(np.zeros((*o.shape,H,L,K),'f4'),np.full((*o.shape,L),-1e4,'f4'))
                    dest[m][0][0,i]=a[0,0];dest[m][1][0,i]=b[0,0]
            self.stats['event_features']+=F;self.stats['mature_surface_coordinates']+=H*L
        d=(x,o,g,mark,y,mn,el);req=original_requests(live.q[:ready+1],f,r,d,pred,live.surface_gates,events)
        p=dict(identity=ident,book=book,side=side,fill=f,r=r,ready=ready,reference=p0['grades']['reference'],data=d,maximum=mx,actual_censored=tuple(actual_censored),pred=pred,requests=req,native_events=native_events,native_pred=native_pred)
        base=grade_path(live,p,r);gc={r:base};grades={}
        for n,v in req.items():
            if v not in gc:gc[v]=grade_path(live,p,v)
            grades[n]=gc[v]
        p['grades']=grades;p['base']=base;self.cache[ident]=p
        self.stats.update(paths=1,landmarks=len(events),request_checks=len(req)-1,grade_links=len(req)*len(STRESSES),hypothetical_post_actual_landmarks=len(actual_censored),enabled_policy_changes=sum(v!=r for n,v in req.items() if n!='reference_4C' and not n.startswith('shadow_')))
    def paths(self,lane,origin):
        return [self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,min(self.live.cutoff,self.parent.cutoff)) if p['identity'] in self.cache]
    def consume(self):
        live=self.live;origins=set()
        for key,st in live.surface_states.items():
            lane,origin=key;t=lane_teacher(lane,origin);ps=self.paths(lane,origin)
            if not ps:continue
            assert all((p['book'],p['side'])==t and p['ready']<live.cutoff for p in ps);origins.add(key);f=np.array([p['fill'] for p in ps],'i4');s=np.array([p['side'] for p in ps],'i1');r=np.array([p['r'] for p in ps],'i4');base=[p['base'] for p in ps];sign=-1 if t[0]==2 else 1
            for name in ps[0]['requests']:
                req=np.array([p['requests'][name] for p in ps],'i4');rows=[p['grades'][name] for p in ps]
                for li,lat in enumerate(STRESSES):self.rows.append(dict(lane=lane,origin=origin,teacher=t,policy=name,latency=lat,signed=metric(live,f,s,r,req,rows,base,li),objective=metric(live,f,s,r,req,rows,base,li,sign)))
            # Original forecast and atlas formulas consume only eligible mature
            # native evidence, not a fabricated native prediction when untrained.
            data=tuple(np.concatenate([p['data'][i] for p in ps]) for i in range(7));x,o,g,m,y,mn,el=data
            for mode in MODES:
                if mode+'_surface' in live.surface_bank:
                    pred=np.concatenate([p['pred'].get(mode,(np.zeros((*p['data'][1].shape,H,L,K),'f4'),None))[0] for p in ps]);self.forecast_rows.extend(dict(lane=lane,origin=origin,teacher=t,domain='frozen_reference',**row) for row in E['forecast'](live.month,'native',data,pred,mode));self.stats['frozen_forecast_known']+=int((y!=NA).sum())
                if mode in st.banks:
                    # Native state forecast is independent of the historical bank.
                    native=np.concatenate([p['native_pred'].get(key,{}).get(mode,(np.zeros((*p['data'][1].shape,H,L,K),'f4'),None))[0] for p in ps]);objective=orient_data(ps,t[0]);self.forecast_rows.extend(dict(lane=lane,origin=origin,teacher=t,domain='native',**row) for row in E['forecast'](live.month,'native',objective,native,mode))
                else:self.stats['native_forecast_unavailable']+=int((y!=NA).sum())
            for group in range(3):
                for b,hs in enumerate(HS):
                    for l,lat in enumerate(LS):
                        eligible=(g>=0)&(g%3==group)&(el[:,:,b,l]>0);known=eligible&(y[:,:,b,l]!=NA);v=y[:,:,b,l][known];mk=m[known];self.atlas_rows.append(dict(lane=lane,origin=origin,teacher=t,state=group,horizon_ms=int(hs),latency=lat,eligible=int(eligible.sum()),known=len(v),positive=int((v+mk>0).sum()),gain25=int((v>25).sum()),loss25=int((v<-25).sum()),delta_sum=int(v.sum())))
            # Native state consumer: no learned bank means unchanged reference,
            # not fabricated forecasts or a historical model substitution.
            native_reqs=[];native_grades=[]
            for p in ps:
                req=original_requests(live.q[:p['ready']+1],p['fill'],p['r'],p['data'],p['native_pred'].get(key,{}),st.gates,p['native_events'].get(key,[]));native_reqs.append(req);gc={p['r']:p['base']}
                for v in set(req.values()):
                    if v not in gc:gc[v]=grade_path(live,p,v)
                native_grades.append({n:gc[v] for n,v in req.items()})
            for name in native_reqs[0]:
                req=np.array([v[name] for v in native_reqs],'i4');rows=[v[name] for v in native_grades]
                for li,lat in enumerate(STRESSES):self.native_rows.append(dict(lane=lane,origin=origin,teacher=t,policy=name,latency=lat,signed=metric(live,f,s,r,req,rows,base,li),objective=metric(live,f,s,r,req,rows,base,li,sign)))
        self.stats.update(recipient_origins=len(origins),lanes=len({k[0] for k in origins}),score_rows=len(self.rows),forecast_rows=len(self.forecast_rows),atlas_rows=len(self.atlas_rows),native_score_rows=len(self.native_rows),native_state_reads=live.surface_state_reads)
        return dict(self.stats,fit_called=False,authority_changed=False)
    def fold(self,lane,origin,next_month):return SurfaceFold(self,lane,origin,next_month)

def orient_data(ps,book):
    data=[np.concatenate([p['data'][i] for p in ps]) for i in range(7)];x,o,g,mark,y,mn,el=data
    if book==0:
        for i,p in enumerate(ps):
            for j in p['actual_censored']:
                x[i,j]=0;o[i,j]=-1;g[i,j]=-1;mark[i,j]=NA;y[i,j]=NA;mn[i,j]=NA;el[i,j]=0
    if book==2:
        maximum=np.concatenate([p['maximum'] for p in ps]);mark=np.where(mark==NA,NA,-mark);y=np.where(y==NA,NA,-y);mn=np.where(maximum==NA,NA,-maximum)
    return tuple(ro(a) for a in (x,o,g,mark,y,mn,el))

class SurfaceFold:
    """Original earlier-month source fit/calibration callable, locked by default."""
    def __init__(self,receiver,lane,origin,next_month):
        self.receiver=receiver;self.live=live=receiver.live;self.teacher=lane_teacher(lane,origin);self.sign=-1 if self.teacher[0]==2 else 1
        if next_month!=live.month+1 or not 2<=next_month<=9:raise ValueError('4D earlier-month fit only')
        self.identity=Identity(lane,origin,self.teacher,next_month,next_month-1,live.cutoff);self.complete=live.cutoff==full_frontier(live.month)
        self.ps=ps=receiver.paths(lane,origin);assert ps
        self.f=np.array([p['fill'] for p in ps],'i4');self.s=np.array([p['side'] for p in ps],'i1');self.r=np.array([p['r'] for p in ps],'i4');self.ready=np.array([p['ready'] for p in ps],'i4');self.base=[p['base'] for p in ps];self.data=orient_data(ps,self.teacher[0]);self.days=live.q['t'][self.f]//86400000
        if self.complete:days=np.unique(self.days)
        else:
            if receiver._source_calendar is None:
                _,sf,_,_=sample(live.month,'R99 broad');receiver._source_calendar=np.unique(h.raw(live.month)['t'][sf]//86400000)
            days=receiver._source_calendar
        self.split=int(days[int(.65*len(days))]*86400000);self.mask=(live.q['t'][self.f]+30000<self.split)&(live.q['t'][self.ready]<self.split);self.cal=live.q['t'][self.f]>=self.split;assert not (self.mask&self.cal).any()
        self.nonempty_groups=0;self.target_rows=0;self.groups=self.check_arguments()
    def check_arguments(self):
        x,o,g,mark,y,mn,el=self.data;count=0
        for mode in MODES:
            signature(E['fit']).bind(self.live.q,self.live.gap,self.f,self.s,self.r,self.data,self.mask,mode)
            for k in range(6):
                i,j=np.where(self.mask[:,None]&(g==k)&(o>0));i,j=i[::2],j[::2];z=E['basis'](x[i,j],mode);v=mark[i,j];assert np.isfinite(z).all()
                for l,lat in enumerate(LS):
                    bv,bk,_=grade_arrays(self.base,STRESSES.index(lat),self.sign);good=(y[i,j,0,l]!=NA)&bk[i];early=np.clip(y[i[good],j[good],0,l]+v[good]-bv[i[good]],-3000,3000).astype('f4');assert len(z[good])==len(early);count+=1;self.nonempty_groups+=int(len(early)>0);self.target_rows+=len(early)
                    for b in range(H):
                        yy=y[i,j,b,l];valid=el[i,j,b,l]>0;good=valid&(yy!=NA);tg=yy[good];target=np.column_stack([np.clip(tg,-3000,3000),tg<-25,tg>25,tg+v[good]>0,np.minimum(3000,np.maximum(0,-mn[i[good],j[good],b,l]))]).astype('f4');assert len(z[valid])==len(good[valid]) and target.shape==(len(z[good]),5);assert np.isfinite(target).all();count+=2;self.nonempty_groups+=int(valid.sum()>0)+int(good.sum()>0);self.target_rows+=int(valid.sum()+good.sum())
        return count
    def fit(self,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
        if not self.complete:raise ValueError('4D complete earlier native month required')
        live=self.live;banks={};gates={k:1e9 for k in GATES}
        # Exact original fit with book-specific reference outcomes. Never invoked
        # in connection-only tests. Fitted coefficients remain separate.
        for mode in MODES:
            refs=iter(grade_arrays(self.base,STRESSES.index(lat),self.sign) for lat in LS);fit=FunctionType(E['fit'].__code__,dict(E,h=SimpleNamespace(grade=lambda *a:next(refs))),E['fit'].__name__);co,early,_=fit(live.q,live.gap,self.f,self.s,self.r,self.data,self.mask,mode);banks[mode]=(ro(co),ro(early));pred=E['predict'](self.data,banks[mode],mode)
            for role in ROLES:
                name=mode+'_'+role;best=0
                for t in (0,10,25,50,100):
                    req=E['policy'](live.q,self.f,self.r,self.data,*pred,role,t);grades=[grade_path(live,p,int(v)) for p,v in zip(self.ps,req)]
                    def score(mask):
                        ii=np.flatnonzero(mask);return [metric(live,self.f[ii],self.s[ii],self.r[ii],req[ii],[grades[i] for i in ii],[self.base[i] for i in ii],STRESSES.index(lat),self.sign) for lat in (0,250,1000)]
                    sc=score(self.cal);delta=min(v['delta_cents'] for v in sc);lost=max(v['lost_known'] for v in sc);changed=int((req[self.cal]!=self.r[self.cal]).sum())
                    if changed>=30 and lost==0 and delta>best:
                        dd=[min(v['delta_cents'] for v in score(self.cal&(self.days==day))) for day in np.unique(self.days[self.cal])]
                        if len(dd)>1 and np.mean(dd)-np.std(dd,ddof=1)/np.sqrt(len(dd))>0:best=delta;gates[name]=t
        st=SurfaceState(self.identity,MappingProxyType(banks),MappingProxyType(gates));validate_state(st,self.identity.decision_month);return st
