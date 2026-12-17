"""4D: causal native event forecast and horizon settlement journal.
All outcomes are read only after the path's strict maturity frontier.
Original 4D source policy/fit is preserved; no fitting in this adapter.
"""
from collections import Counter
from types import MappingProxyType
import ctypes as C, json, ast
import numpy as np
from h06r4b_probability_runtime import ProbabilityEvent
from h06r4b_native_folds import lane_teacher, untrained_states
from h06r4r_event_consumer import api
from h06r4d_source import W,D,E,F,S,H,L,K,HS,LS,NA,INF,MODES,ROLES,STRESSES,ptr,immutable_npz,lib
P=C.c_void_p
# Bind original event-local mathematics through the original AST. Stop before
# reducing across events; retain original role masks and extension conditions.
tree=ast.parse((D/'run.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='policy')
# The extension assignment and role guards are copied directly from original.
ix=next(i for i,n in enumerate(fn.body) if isinstance(n,ast.If))
body=fn.body[:ix];assert any(isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='mask' for t in n.targets) for n in body)
extension=fn.body[ix];assert isinstance(extension,ast.If)
# Extract the first three statements, before the cross-event search for a target.
assert isinstance(extension.body[0],ast.Assign)
loc=ast.FunctionDef(name='event_policy',args=fn.args,body=body+[ast.Assign(targets=[ast.Name(id='at',ctx=ast.Store())],value=ast.Call(func=ast.Attribute(value=ast.Name(id='np',ctx=ast.Load()),attr='zeros_like',ctx=ast.Load()),args=[ast.Name(id='eligible',ctx=ast.Load())],keywords=[])),ast.If(test=extension.test,body=extension.body[:3],orelse=[]),ast.Return(value=ast.Tuple(elts=[ast.Name(id=n,ctx=ast.Load()) for n in ('mask','at','best','v','imcover')],ctx=ast.Load()))],decorator_list=[])
# The original first three extension statements are at=..., runner if, recover if.
assert all(isinstance(n,ast.If) for n in extension.body[1:3])
namespace=dict(E);exec(compile(ast.fix_missing_locations(ast.Module(body=[loc],type_ignores=[])),str(D/'run.py'),'exec'),namespace);event_policy=namespace['event_policy']
NAMES=tuple(n for m in MODES for role in ROLES for n in (m+'_'+role,'shadow_'+m+'_'+role))
def choices(q,f,d,pred,gates):
    off=int(d[1][0,0]);out=np.full((len(NAMES),3),-1,'i1');out[:,0]=0;out[:,2]=0
    for i,n in enumerate(NAMES):
        name=n.removeprefix('shadow_');mode,role=name.split('_',1);t=25 if n.startswith('shadow_') else gates.get(name,1e9)
        if mode not in pred or t>=1e8:continue
        p,e=pred[mode];farr=np.array([f],'i4')
        mask,_,best,v,cover=event_policy(q,farr,np.array([-1],'i4'),d,p,e,role,t)
        _,at,_,_,_=event_policy(q,farr,np.array([off],'i4'),d,p,e,role,t)
        out[i]=(int(mask[0,0]),int(best[0,0]) if at[0,0] else -1,int(v[0,0]<=0 or cover[0,0]<.96))
    return out

class SurfaceEvent(ProbabilityEvent):
    def __init__(self,*args,surface_states=None,**kw):
        super().__init__(*args,**kw)
        from h06r4d_native_state import validate_state,untrained_surface_states
        self.surface_states={};self.surface_state_reads=0
        for st in (untrained_surface_states(self.month) if surface_states is None else surface_states):
            key=validate_state(st,self.month)
            if key in self.surface_states:raise ValueError("4D duplicate state")
            self.surface_states[key]=st
        self.surface_bank=immutable_npz(D/f'models_{self.month}.npz');self.surface_gates=json.loads((D/f'gates_{self.month}.json').read_text());self.surface_events={};self.surface_error=None;self.surface_rows=None;self.surface_index={}
        assert api(self.lib,'hg_h06r4d_enable',[P])(self.h)
    def observe(self,*args):
        if not super().observe(*args):return 0
        try:
            key=(args[0],args[2],args[3]);ev=self.events[key];off=ev['event']-ev['fill'];d=(ev['x'][None,None,:],np.array([[off]],'i4'),np.array([[ev['g']]],'i1'),np.array([[ev['mark']]],'i4'),None,None,None)
            # No outcome labels or later quotes passed into original predictor.
            pred={m:E['predict'](d,(self.surface_bank[m+'_surface'],self.surface_bank[m+'_early']),m) for m in MODES if m+'_surface' in self.surface_bank}
            prefix=self.q[:ev['event']+1];self.surface_events[key]=(pred,choices(prefix,ev['fill'],d,pred,self.surface_gates))
            # Post-Actual-request events are hypothetical continuation evidence,
            # not Actual learner observations. A native bank may observe them
            # only to resolve a hypothetical veto already selected at reference.
            native={}
            for recipient,st in self.surface_states.items():
                teacher=st.identity.teacher
                if teacher[1]!=ev['side']:continue
                if teacher[0]==0 and ev['actual']!=ev['side']:continue
                if recipient in ev['routes']:self.surface_state_reads+=1
                if st.banks:
                    forecasts={m:E['predict'](d,bank,m) for m,bank in st.banks.items()}
                    native[recipient]=(forecasts,choices(prefix,ev['fill'],d,forecasts,st.gates))
            if native:ev['surface_native']=MappingProxyType(native)
            return 1
        except Exception as exc:self.surface_error=repr(exc);self.error=self.surface_error;return 0
    def read_journal(self):
        assert self.error is None and self.surface_error is None,(self.error,self.surface_error)
        n=api(self.lib,'hg_h06r4d_count',[P],C.c_int64)(self.h);assert n>=0
        rows=np.empty((n,10),'i4');assert api(self.lib,'hg_h06r4d_copy',[P,P,C.c_int64])(self.h,ptr(rows),n)
        order=np.lexsort((rows[:,4],rows[:,3],rows[:,2],rows[:,1],rows[:,0]));rows=rows[order];self.surface_rows=rows
        if n:
            assert not np.any(np.all(rows[1:,:5]==rows[:-1,:5],axis=1));starts=np.r_[0,np.flatnonzero(np.any(rows[1:,:3]!=rows[:-1,:3],axis=1))+1,n]
            self.surface_index={tuple(map(int,rows[a,:3])):rows[a:b,3:] for a,b in zip(starts[:-1],starts[1:])}
        return rows
    def labels(self,key,ready):
        ev=self.events[key];f=ev['fill'];j=ev['event'];assert j<ready<=self.cutoff
        eligible=np.broadcast_to((self.q['t'][j]+HS<=self.q['t'][f]+29000)[:,None],(H,L)).astype('i1').copy();y=np.full((H,L),NA,'i4');mn=y.copy();mx=y.copy()
        for b,l,trigger,settle,delta,minimum,maximum in self.surface_index.get(key,()):
            assert eligible[b,l] and j<=trigger<settle<self.cutoff
            if settle<=ready:y[b,l]=delta;mn[b,l]=minimum;mx[b,l]=maximum
        return y,mn,eligible,mx
    def verify_surface(self):
        self.read_journal();stats=Counter();keys=list(self.surface_events);assert set(self.surface_index)<=set(keys)
        for start in range(0,len(keys),256):
            block=keys[start:start+256];n=len(block);f=np.array([self.events[k]['fill'] for k in block],'i4');s=np.array([k[1] for k in block],'i1');o=np.full((n,S),-1,'i4');o[:,0]=[k[2]-v for k,v in zip(block,f)];y=np.full((n,S,H,L),NA,'i4');mn=y.copy();el=np.zeros(y.shape,'i1');lib.labels(ptr(self.q),len(self.q),ptr(self.gap),ptr(f),ptr(s),ptr(o),n,ptr(y),ptr(mn),ptr(el))
            for i,k in enumerate(block):
                yy,mm,ee,xx=self.labels(k,self.cutoff);np.testing.assert_array_equal(yy,y[i,0]);np.testing.assert_array_equal(mm,mn[i,0]);np.testing.assert_array_equal(ee,el[i,0]);stats['native_label_coordinates']+=H*L;stats['known_horizons']+=int((yy!=NA).sum());stats['eligible_horizons']+=int(ee.sum());stats['observations']+=1
                for b,l,trigger,settle,delta,minimum,maximum in self.surface_index.get(k,()):
                    target=self.q['t'][k[2]]+HS[b];assert trigger==max(k[2],int(np.searchsorted(self.q['t'],target)));assert settle==max(trigger+1,int(np.searchsorted(self.q['t'],self.q['t'][trigger]+LS[l])))
                    ev=self.events[k];f=ev['fill'];j=ev['event'];cash=self.q['b'][f]-self.q['a'][j:settle+1]-2 if k[1] else self.q['b'][j:settle+1]-self.q['a'][f]-2;assert int(cash.max())-ev['mark']==maximum;stats['maximum_excursion_checks']+=1
        assert stats['known_horizons']==len(self.surface_rows)
        stats['forecast_events']=sum(bool(p) for p,c in self.surface_events.values());stats['recipient_lanes']=len({k for k,o in self.routes});stats['recipient_origins']=len(self.routes)
        return dict(stats,fit_called=False,authority_changed=False)
