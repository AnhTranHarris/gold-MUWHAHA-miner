"""Loss/Profit/Actual raw original R99/R61 frames, causal and identity-bound.
No new model fitting, coefficients or economic fusion. Empty masks mean no bank.
"""
from pathlib import Path
import ctypes as C
import json
import numpy as np
from .triple_handoff import digest,bind,ptr,P,I,L,read_entry
FRAME=np.dtype([('fill','<i8'),('value','<f4',(3,2,56)),('valid','u1',(3,2,56))])
assert FRAME.itemsize==1688
CALL=C.CFUNCTYPE(I,P,I,L,L,I,I,I,C.POINTER(I))

class RouteHandoff:
    def __init__(self,offers,q,path=None,*,quote_sha256=None,loss_manifest=None):
        f=np.asarray(offers,'i8');self.frames=np.zeros(len(f),FRAME);self.frames['fill']=f
        self.identity=None
        if path is None:return
        path=Path(path);r=json.loads(path.with_suffix('.json').read_text())
        if r['data_sha256']!=digest(path) or r['quote_sha256']!=quote_sha256 or r['new_fit'] is not False:raise ValueError('source-exact route identity')
        W=Path(__file__).resolve().parents[1];m=int(r['month']);models=r['source_model_sha256'];expected=[digest(W/'original_v16'/f'policy_heads_1_{m}.npz'),digest(W/'original_v12'/f'heads_1_{m}.npz')]
        if models[:2]!=expected:raise ValueError('original dual heads identity mismatch')
        if len(models)==4 and loss_manifest is not None and models[2:]!=[loss_manifest['loss_model_sha256'],loss_manifest['loss_r61_model_sha256']]:raise ValueError('loss forecast bank identity mismatch')
        with np.load(path,allow_pickle=False) as z:
            n=len(f);np.testing.assert_array_equal(z['f'][:n],f);np.testing.assert_array_equal(z['decision_ms'][:n],q['t'][f-1]);v=z['value'][:n];m=z['valid'][:n];cut=z['loss_fit_end_ms'][:n]
            if v.shape!=(n,3,2,56) or m.shape!=v.shape or np.any(m>1) or not np.isfinite(v[m.astype(bool)]).all():raise ValueError('raw original frame ABI')
            if np.any(m[:,2].any(axis=(1,2)) & ((cut<0)|(cut>=q['t'][f-1]))):raise ValueError('noncausal loss forecast')
            if np.any(m[:,2]) and (len(models)!=4 or loss_manifest is None):raise ValueError('independent loss provenance must be supplied')
            self.frames['value']=v;self.frames['valid']=m
        self.identity=r
    def bind(self,lib,h):
        if bind(lib,'hg3_routes_enable',[P,P,I])(h,ptr(self.frames),len(self.frames))!=1:raise RuntimeError('original raw adviser binding rejected')
    def read(self,lib,h,k):
        x=np.zeros(1,FRAME)
        if bind(lib,'hg3_routes_publication',[P,I,P])(h,k,ptr(x))!=1:return None
        return x[0]
    def receipt(self,lib,h):
        x=np.zeros(9,'i8');assert bind(lib,'hg3_routes_counts',[P,P,I])(h,ptr(x),len(x))==1
        return dict(source_bound=self.identity is not None,valid_source_fields=self.frames['valid'].sum((0,2,3)).tolist(),native_publications=x[6:].tolist(),six_directed_matured_updates=x[:6].tolist(),decisions=int(bind(lib,'hg3_routes_decisions',[P],L)(h)),new_fit=False)

class JointEntryPort:
    """Pre-fill consumer of current source evidence; no default fitted decision.
    Observer mode never changes protected economic authority. A research caller
    can inject a qualified consumer later without rewriting the native engine.
    """
    def __init__(self,lib,h,consumer=None,*,authority=False,full_offer_research=False):
        if (authority or full_offer_research) and consumer is None:raise ValueError('explicit research consumer required')
        if full_offer_research and authority:raise ValueError('select one research authority mode')
        self.lib=lib;self.h=h;self.consumer=consumer;self.error=None;self.calls=0;self.frontier=None
        self.context=bind(lib,'hg3_joint_entry_context',[P,I,L,P,P]);self.projection=bind(lib,'hg3_routes_publication',[P,I,P]);self.cb=CALL(self._receive)
        if bind(lib,'hg3_joint_entry_bind',[P,CALL,I])(h,self.cb,2 if full_offer_research else int(authority))!=1:raise RuntimeError('joint entry consumer connection rejected')
    def _receive(self,h,k,d,t,state,parent,dual,out):
        try:
            self.calls+=1;self.frontier=(k,d)
            if self.consumer is not None:
                out[0]=int(self.consumer(self,h,k,d,t,state,parent,dual))
            else:out[0]=dual
            return 1
        except Exception as e:self.error=repr(e);return 0
        finally:self.frontier=None
    def evidence(self,k,d):
        geo=np.empty(264,'f4');clock=np.empty(80,'i8');x=np.zeros(1,FRAME)
        if self.context(self.h,k,d,ptr(geo),ptr(clock))!=1:raise RuntimeError('joint evidence outside current frontier')
        if self.projection(self.h,k,ptr(x))!=1:raise RuntimeError('raw source publication missing')
        return geo,clock,x[0]
    def _current(self):
        if self.frontier is None:raise RuntimeError('decision evidence is available only at the causal native callback')
        return self.frontier
    def recipient(self,book,side):
        """All six recipient lanes use the same original native evidence ABI."""
        from .entry_evidence import Recipient
        if book not in (0,1,2) or side not in (0,1):raise ValueError('invalid directional recipient')
        return Recipient(self,book,side,self._current())
    def specialist(self,recipient,side,source):
        k,d=self._current();return read_entry(self.lib,self.h,k,recipient,side,source,d)
    def peer_moment(self,edge,teacher_side,recipient_side,teacher_horizon,recipient_horizon):
        self._current();x=np.empty(55,'f8');assert bind(self.lib,'hg3_read_pair',[P,I,I,I,I,I,P,I])(self.h,edge,teacher_side,recipient_side,teacher_horizon,recipient_horizon,ptr(x),len(x))==1;return x
    def calibration(self,edge,origin,teacher_side,recipient_side,teacher_horizon,recipient_horizon):
        self._current();x=np.empty(9,'f8');assert bind(self.lib,'hg3_read_calibration',[P,I,I,I,I,I,I,P,I])(self.h,edge,origin,teacher_side,recipient_side,teacher_horizon,recipient_horizon,ptr(x),len(x))==1;return x
    def publication(self,recipient,origin,side,horizon):
        self._current();x=np.empty(4,'f8');assert bind(self.lib,'hg3_read_publication',[P,I,I,I,I,P,I])(self.h,recipient,origin,side,horizon,ptr(x),len(x))==1;return x
    def route_moment(self,edge,teacher_side,recipient_side,horizon,field):
        self._current();x=np.empty(8,'f8');assert bind(self.lib,'hg3_routes_read',[P,I,I,I,I,I,P,I])(self.h,edge,teacher_side,recipient_side,horizon,field,ptr(x),len(x))==1;return x
    def ln_source(self):
        k,d=self._current();m=np.empty(4,'i8');x=np.empty(1208,'f4');y=np.empty(26,'f8');ok=bind(self.lib,'hg3_ln_source_frame',[P,I,L,P,P,P])(self.h,k,d,ptr(m),ptr(x),ptr(y));return (m,x,y) if ok else None
    def family_source(self,family):
        k,d=self._current();o=bind(self.lib,'hg3_family_ordinal',[P,I,I],L)(self.h,k,family)
        if o<0:return None
        if o>d:raise RuntimeError('family source is not causal')
        n=bind(self.lib,'hg3_family_width',[P,I])(self.h,family);x=np.empty(n,'f4');assert bind(self.lib,'hg3_family_read',[P,I,I,P,I])(self.h,k,family,ptr(x),n)==1;return o,x
    def journal(self,n):
        x=np.empty((n,8),'i8');assert bind(self.lib,'hg3_joint_entry_read',[P,P,I])(self.h,ptr(x),n)==1
        if self.error:raise RuntimeError(self.error)
        return x

    def coverage(self):
        """Exact native union versus existing paired execution rows, not a trade filter."""
        out=np.empty(5,'i8')
        if bind(self.lib,'hg3_joint_entry_coverage',[P,P,I])(self.h,ptr(out),len(out))!=1:
            raise RuntimeError('live native union coverage unavailable')
        r=dict(zip(('scheduled','native','matched','scheduled_only','native_only'),map(int,out)))
        n=bind(self.lib,'hg3_joint_entry_gap_count',[P])(self.h)
        if n<0:raise RuntimeError('native union gap count failed')
        gaps=np.empty((n,2),'i8')
        if n and bind(self.lib,'hg3_joint_entry_gap_read',[P,P,I])(self.h,ptr(gaps),n)!=1:raise RuntimeError('native union gap read failed')
        if n!=r['scheduled_only']+r['native_only']:raise RuntimeError('native union coverage inconsistency')
        r['gaps']=gaps.tolist();r['complete']=r['scheduled']==r['native']==r['matched'] and n==0
        return r
