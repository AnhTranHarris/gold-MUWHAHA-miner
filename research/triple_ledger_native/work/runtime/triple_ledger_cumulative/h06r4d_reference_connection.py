"""Exact 4D reference populations, separate from native book-specific outcomes.
Every reference label is gated by its original 30-second observation horizon.
No retrospective reference identity is assigned to an actual trade.
"""
from collections import Counter
from types import MappingProxyType
import numpy as np
from h06r4d_source import W,D,E,h,grid,ptr,HS,LS,NA,MODES,ROLES,CONFIGS,STRESSES,sample,verify_oracle,immutable_npz
from h06r4c_pretraining import ro
from h06r4d_native_state import lane_teacher,untrained_surface_states
import json

class SurfaceReference:
    def __init__(self,month,cutoff):
        self.month=month;self.full=h.raw(month);assert 0<cutoff<=len(self.full);self.cutoff=cutoff;self.q=self.full[:cutoff];self.gap=E['gapof'](self.q);self.bank=immutable_npz(D/f'models_{month}.npz');self.gates=json.loads((D/f'gates_{month}.json').read_text());self.decisions=immutable_npz(D/f'decisions_{month}.npz');self.cache={};self.populations={};self.stats=Counter()
    def population(self,c):
        if c not in ('source',*CONFIGS):raise ValueError('4D reference population')
        if c not in self.populations:
            if c=='source':
                verify_oracle(self.month);f,s=h.source(self.month,self.full);ix=np.sort(np.random.default_rng(95000+self.month).choice(len(f),min(1000,len(f)),False));f,s=f[ix],s[ix];r=np.full(len(f),-1,'i4')
            else:
                ix,f,s,r=sample(self.month,c);np.testing.assert_array_equal(ix,self.decisions[c+'_sample_index'])
            ready=np.searchsorted(self.q['t'],self.full['t'][f]+30000,side='right');self.populations[c]=tuple(ro(np.asarray(v)) for v in (ix,f,s,r,ready))
        return self.populations[c]
    def block(self,c,side,cutoff):
        if not 0<cutoff<=self.cutoff or side not in (0,1):raise ValueError('4D causal source frontier')
        ck=(c,side,cutoff)
        if ck in self.cache:return self.cache[ck]
        ix,f,s,r,ready=self.population(c);take=(ready<cutoff)&(s==side);sel=np.flatnonzero(take);ix,f,s,r,ready=[ro(v[sel]) for v in (ix,f,s,r,ready)];q=self.q[:cutoff];gap=self.gap[:cutoff]
        # All population rows retained in the separate reference domain. Empty
        # support is explicit; no synthetic samples are produced.
        if not len(f):
            out=MappingProxyType(dict(indices=ix,fill=f,side=s,reference=r,ready=ready,data=None,requests=MappingProxyType({}),forecast=(),scores=(),atlas=(),reference_only=True));self.cache[ck]=out;return out
        e=grid.make(ptr(q),len(q));assert e
        try:data=tuple(ro(v) for v in E['data'](q,gap,e,f,s,r))
        finally:grid.destroy(e)
        x,o,g,mark,y,mn,el=data;assert np.all(f>=0) and np.all(ready<cutoff)
        assert np.all((o<=0)|(f[:,None]+o<ready[:,None]));req={'reference_4C':r};forecasts=[];scores=[];atlas=[]
        if c!='source':
            for mode in MODES:
                if mode+'_surface' not in self.bank:continue
                p,early=E['predict'](data,(self.bank[mode+'_surface'],self.bank[mode+'_early']),mode);forecasts.extend(E['forecast'](self.month,c,data,p,mode))
                for role in ROLES:
                    name=mode+'_'+role;t=self.gates[name];req[name]=ro(E['policy'](q,f,r,data,p,early,role,t) if t<1e8 else r.copy());req['shadow_'+name]=ro(E['policy'](q,f,r,data,p,early,role,25))
            for name,rr in req.items():
                np.testing.assert_array_equal(rr,self.decisions[c+'_'+name][sel]);self.stats['archived_request_checks']+=len(rr)
                for lat in STRESSES:scores.append(dict(policy=name,latency=lat,**E['metrics'](q,gap,f,s,r,rr,lat)))
        else:req={}
        for st in range(3):
            for b,hs in enumerate(HS):
                for l,lat in enumerate(LS):
                    eligible=(g>=0)&(g%3==st)&(el[:,:,b,l]>0);known=eligible&(y[:,:,b,l]!=NA);v=y[:,:,b,l][known];mk=mark[known];atlas.append(dict(state=st,horizon_ms=int(hs),latency=lat,eligible=int(eligible.sum()),known=len(v),positive=int((v+mk>0).sum()),gain25=int((v>25).sum()),loss25=int((v<-25).sum()),delta_sum=int(v.sum())))
        out=MappingProxyType(dict(indices=ix,fill=f,side=s,reference=r,ready=ready,data=data,requests=MappingProxyType(req),forecast=tuple(forecasts),scores=tuple(scores),atlas=tuple(atlas),reference_only=True));self.cache[ck]=out;self.stats.update(paths=len(f),landmarks=int((o>0).sum()),forecast_rows=len(forecasts),score_rows=len(scores),atlas_rows=len(atlas));return out
    def source_read(self,lane,origin,c,cutoff):
        teacher=lane_teacher(lane,origin);z=self.block(c,teacher[1],cutoff);assert (z['side']==teacher[1]).all() and (z['ready']<cutoff).all();return dict(recipient=lane,origin=origin,teacher=teacher,population=c,**z)
    def consume(self,states=None):
        self.bindings={};stats=Counter()
        for st in (untrained_surface_states(self.month) if states is None else states):
            lane,origin=st.identity.lane,st.identity.origin
            for c in ('source',*CONFIGS):
                v=self.source_read(lane,origin,c,self.cutoff);self.bindings[lane,origin,c]=v;stats['bindings']+=1;stats['nonempty_bindings']+=bool(len(v['fill']));stats['recipient_paths']+=len(v['fill']);stats['forensic_only_bindings']+=int(c=='source')
        return dict(stats,**self.stats,source_only=True,fit_called=False,authority_changed=False)
