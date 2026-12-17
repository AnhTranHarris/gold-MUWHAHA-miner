"""Read-only 4B event policy and matured economic receiver. No fitting.
Original policy is evaluated at the observed event with action tokens instead
of unavailable future trigger offsets. Tokens never enter execution or grading.
"""
from collections import Counter
from types import MappingProxyType,FunctionType,SimpleNamespace
from dataclasses import dataclass
from inspect import signature
import numpy as np
from h06r4b_event_connection import HazardEvent,W,D,B,H,O,scan,ro,NA,INF,MODES,ROLES,LAT,GATE_NAMES,LANES,lane_teacher

NAMES=tuple(n for name in GATE_NAMES for n in (name,'shadow_'+name))

def choices(e,gates,mem):
    out=np.full((len(NAMES),2),-1,'i1');out[:,0]=0
    off=e['event']-e['fill']; group=e['g'];st=group%3
    for mode,p in e['forecasts'].items():
        for use in ((False,True) if mode=='reanchor' else (False,)):
            keys=[mode+'_'+r+('_memory' if use else '') for r in ROLES]
            ts=sorted({25,*[gates[k] for k in keys if gates[k]<1e8]});n=len(ts);rows=2*n
            x=np.broadcast_to(e['x'],(rows,1,40));o=np.full((rows,1),off,'i4');g=np.full((rows,1),group,'i1');im=np.full((rows,1),NA,'i4');ty=np.full((rows,1,6),3,'i1');ca=np.full((rows,1,6),NA,'i4');rr=np.broadcast_to(np.arange(-100,-106,-1,dtype='i4'),(rows,1,6));mk=np.full((rows,1),e['mark'],'i4')
            pp=tuple(np.repeat(z,rows,axis=0) for z in p);r=np.array([-1]*n+[off]*n,'i4');t=np.asarray(ts+ts)[:,None]
            a=B['policy'](r,(x,o,g,im,ty,ca,rr,mk),pp,mode,'joint',t,mem if use else None)
            for key,role in zip(keys,ROLES):
                for name,t0 in ((key,gates[key]),('shadow_'+key,25)):
                    if t0>=1e8:continue
                    i=ts.index(t0);k=NAMES.index(name)
                    if role=='joint' or (role=='harvest' and st==2) or (role=='survive' and st!=2):out[k,0]=a[i]==off
                    if role=='joint' or (role=='runner' and st==2) or (role=='recover' and st!=2):
                        if a[n+i]<=-100:out[k,1]=-100-a[n+i]
    return ro(out)

class PolicyEvent(HazardEvent):
    def observe(self,*args):
        if not super().observe(*args):return 0
        try:
            e=self.events[args[0],args[2],args[3]];e['choices']=choices(e,self.gates,self.memory);return 1
        except Exception as exc:self.error=repr(exc);return 0

def event_requests(r,d,rows):
    o=d[1][0];rr=d[6][0];out={'reference':int(r)}
    for k,name in enumerate(NAMES):
        v=int(r)
        for i,e in rows:
            if (r<=0 or o[i]<r) and e['choices'][k,0]:v=int(o[i]);break
        else:
            for i,e in rows:
                if o[i]==r:
                    a=int(e['choices'][k,1]);v=int(rr[i,a]) if a>=0 else int(r);break
        out[name]=v
    return out

def recorded_path(live,trade,side,fill,ref,*,actual=False,witness=None):
    d=tuple(a.copy() for a in (scan(live.q,[fill],[side],[ref]) if witness is None else witness));x,o,g,im,ty,ca,rr,mk=d;rows=[]
    for i in np.flatnonzero(o[0]>0):
        j=int(fill+o[0,i]);key=(trade,side,j);e=live.events[key]
        np.testing.assert_array_equal(x[0,i],e['x']);assert g[0,i]==e['g'] and mk[0,i]==e['mark']
        if actual and not(e['actual_open'] or e['flags']&4):
            x[0,i]=0;o[0,i]=-1;g[0,i]=-1;im[0,i]=NA;ty[0,i]=3;ca[0,i]=NA;rr[0,i]=-1;mk[0,i]=NA;continue
        x[0,i]=e['x'];g[0,i]=e['g'];mk[0,i]=e['mark'];immediate=live.res.get((*key,6),(3,NA,-1,-1));assert immediate[1]==im[0,i];im[0,i]=immediate[1]
        for a in range(6):
            got=live.res.get((*key,a),(3,NA,-1,-1));assert tuple(got[:3])==(ty[0,i,a],ca[0,i,a],rr[0,i,a]);ty[0,i,a],ca[0,i,a],rr[0,i,a]=got[:3]
        rows.append((int(i),e))
    requests=event_requests(ref,d,rows);p={}
    for mode in live.bank:
        pred=(np.full((1,64),-10000,'f4'),np.zeros((1,64,6,4),'f4'),np.zeros((1,64,6),'f4'))
        for i,e in rows:
            for a,b in zip(pred,e['forecasts'][mode]):a[:,i:i+1]=b
        p[mode]=pred
        for name in NAMES:
            key=name.removeprefix('shadow_')
            if not key.startswith(mode+'_'):continue
            t=25 if name.startswith('shadow_') else live.gates[key];role=key[len(mode)+1:].removesuffix('_memory');v=ref if t>=1e8 else int(B['policy'](np.array([ref],'i4'),d,pred,mode,role,t,live.memory if key.endswith('_memory') else None)[0]);assert requests[name]==v,(trade,side,name,requests[name],v)
    return d,rows,requests,p

def grade(live,fill,side,req,ready,reference=None):
    out=[]
    for li,lat in enumerate(LAT):
        if reference is None:v,k,e=H['grade'](live.q,live.gap,np.array([fill],'i4'),np.array([side],'i1'),np.array([req],'i4'),lat);v,k,e=int(v[0]),bool(k[0]),int(e[0])
        else:v,k,e=int(reference['cash'][0,li]),bool(reference['known'][0,li]),int(reference['exit'][0,li])
        assert not k or e<=ready,(fill,req,ready,e);out.append((v if k else 0,k,e if k else -1))
    return tuple(out)

def score(q,f,s,r,req,rows,base,li,sign=1):
    def arrays(z):return (np.array([sign*v[li][0] for v in z],'i8'),np.array([v[li][1] for v in z],bool),np.array([v[li][2] for v in z],'i4'))
    witness=iter((arrays(rows),arrays(base)));func=FunctionType(O['score'].__code__,dict(np=np,h=SimpleNamespace(grade=lambda *args:next(witness))),O['score'].__name__);return func(q,None,f,s,r,req,LAT[li])

class Receiver:
    def __init__(self,parent,live):
        self.parent=parent;self.live=live;self.cache={};self.scores=[];self.memory={};self.folds={};self.stats=Counter()
        entries=[(ident,p) for ident,p in parent.cache.items() if p is not None];self.stats["unavailable_paths"]=len(parent.cache)-len(entries)
        data=scan(live.q,[p["fill"] for _,p in entries],[ident[2] for ident,_ in entries],[int(p["requests"]["reference"][0]) for _,p in entries]) if entries else None
        for i,(ident,p) in enumerate(entries):
            trade,book,side=ident;f=p['fill'];r=int(p['requests']['reference'][0]);ready=int(p['ready']);assert ready<live.cutoff
            d,rows,req,forecast=recorded_path(live,trade,side,f,r,actual=book==0,witness=tuple(a[i:i+1] for a in data))
            ref=grade(live,f,side,r,ready,p['grades']['reference']);gc={r:ref};grades={}
            for n,v in req.items():
                if v not in gc:gc[v]=grade(live,f,side,v,ready)
                grades[n]=gc[v]
            self.cache[ident]=dict(identity=ident,fill=f,side=side,book=book,ready=ready,r=r,data=d,requests=req,grades=grades,forecast=forecast)
            self.stats.update(paths=1,landmarks=len(rows),request_checks=len(req)-1,grade_links=len(req)*len(LAT),censored_paths=int(not rows))
    def consume(self):
        for lane in self.parent.histories:
            for origin in ('own','peer'):
                if origin=='peer' and lane[2]<0:continue
                teacher=lane_teacher(lane,origin);ps=[self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,min(self.live.cutoff,self.parent.cutoff)) if p['identity'] in self.cache];key=(lane,origin)
                if not ps:continue
                assert all((p['book'],p['side'])==teacher and p['ready']<self.live.cutoff for p in ps)
                f=np.array([p['fill'] for p in ps],'i4');s=np.array([p['side'] for p in ps],'i1');r=np.array([p['r'] for p in ps],'i4');base=[p['grades']['reference'] for p in ps];d=tuple(ro(np.concatenate([p['data'][i] for p in ps])) for i in range(8));sign=-1 if teacher[0]==2 else 1
                for n in ps[0]['requests']:
                    req=np.array([p['requests'][n] for p in ps],'i4');rows=[p['grades'][n] for p in ps]
                    for li in range(len(LAT)):self.scores.append(dict(recipient=lane,origin=origin,teacher=teacher,policy=n,latency=LAT[li],signed=score(self.live.q,f,s,r,req,rows,base,li),objective=score(self.live.q,f,s,r,req,rows,base,li,sign)))
                # Frozen hypothetical own-policy memory is NOT a native fitted state.
                name='reanchor_joint_memory';rq=np.array([p['requests'][name] for p in ps],'i4');v=np.array([p['grades'][name][0][0] for p in ps]);k=np.array([p['grades'][name][0][1] for p in ps]);self.memory[key]=ro(B['memory'](d,rq,v,k));self.stats['memory_coordinates']+=self.memory[key].size
                rv=np.array([v[0][0] for v in base]);rk=np.array([v[0][1] for v in base]);mask=np.ones(len(ps),bool);args={m:(d,mask,rv,rk,m) for m in MODES}
                for a in args.values():signature(B['fit']).bind(*a)
                self.folds[key]=MappingProxyType(dict(teacher=teacher,month=self.live.month,frontier=self.live.cutoff,complete=False,source_callable=B['fit'],argument_schema=tuple(signature(B['fit']).parameters),binding_count=len(args)))
                self.stats.update(recipient_origins=1,recipient_paths=len(ps),fit_signature_bindings=len(args))
        self.stats['lanes']=len({k[0] for k in self.folds});self.stats['score_rows']=len(self.scores);return dict(self.stats,fit_called=False,authority_changed=False,scope='event policy, original matured grader and hypothetical memory; native chronological fold/state consumers not qualified')
    def fit(self,*args,**kw):raise PermissionError('4B training locked')
