"""Offer-local original frozen adviser publications; no historical offer lookup.
Authenticated causal source bundle selection; no fitting. Missing loss fitting stays unavailable.
The source callbacks must have published the current causal V16/V12 inputs.
"""
import ctypes as C
import json
from pathlib import Path
from r99_operational_port import OperationalR99Port
import numpy as np
from .route_handoff import FRAME
from .model_catalog import ModelCatalog
from .triple_handoff import bind,digest,P,I,L,ptr
from original_r99.route_inference import infer
W=Path(__file__).resolve().parents[1]
ROUTE=C.CFUNCTYPE(I,I,L,L,L,I,P)
class ForwardOperationalR99Port(OperationalR99Port):
    """Original fold-specific router state changes; native books and snapshot stay live."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.offer_history=[];self.fold_transitions=[]
    def on_offer(self,source,row):
        m=int(source.month)
        if m!=self.month:
            if m<self.month:raise ValueError('reverse chronological source fold')
            self.fold_transitions.append((self.month,m,int(row['d']),len(self.latest_records)))
            self.month=m;self.reference_router=None;self.native_router=None
        super().on_offer(source,row)
        self.offer_history.append(row)

class ForwardEntryBank:
    def __init__(self,lib,h,capacity,month,v16,v12,*,catalog=None):
        self.catalog=catalog if catalog is not None else ModelCatalog.approved_archive()
        self.last_decision_ms=None
        # Bind the same immutable catalog to every native source callback.
        # Do not permit an accidental fallback to the historical date clock.
        self.catalog.bind_native(lib,h)
        self.month=0;self.v16=v16;self.fold_log=[];self.frame_month=np.zeros(capacity,'u1');self.v12=v12;self.count=0;self.error=None;self.slots=np.full(3,-1,'i8');self.frames=np.zeros(capacity,FRAME);self.hashes=[]
        self.advice=np.full((capacity,7,9),np.nan,'f4');self.states=np.full(capacity,-2,'i1');self.groups=np.full(capacity,-1,'i1');self.legacy=np.tile(np.array([0,1],'i1'),(capacity,1))
        # Bind once, including cold start. -2 marks a genuinely unavailable bank.
        assert bind(lib,'sp43_init',[P,I,P,P,P,P])(h,0,*map(ptr,(self.advice,self.states,self.groups,self.legacy)))==1
        assert bind(lib,'hg3_entry_peer_enable',[P])(h)==1
        # The existing independent loss bank was previously never bound in forward mode.
        # Use its authenticated original eligibility, without re-fitting or relabeling Profit.
        receipt=json.loads((W.parent/'tl_run_results/inherited_dual_entry/m07_loss_entry.json').read_text())
        if receipt['independent_loss_bank'] is not True or receipt['no_new_fit'] is not True or receipt['objective']!='maximum-loss-severity':raise ValueError('invalid loss bank lineage')
        self.loss_cutoff=int(receipt['prior_cutoff_ms']);self.loss_hashes=[];self.loss_weights=[]
        for name,key in [('policy_heads_1_7.npz','loss_model_sha256'),('r61_loss_heads.npz','loss_r61_model_sha256')]:
            path=W/'original_r99/frozen_loss_models'/name;hsh=digest(path)
            if hsh!=receipt[key]:raise ValueError('frozen original loss model hash mismatch')
            self.loss_hashes.append(hsh)
            with np.load(path,allow_pickle=False) as z:self.loss_weights.append(dict(z))
        self.loss_advice=np.full_like(self.advice,np.nan);self.loss_states=np.full_like(self.states,-2);self.loss_groups=np.full_like(self.groups,-1);self.loss_legacy=self.legacy.copy();self.loss_valid=np.zeros(capacity,'u1');self.loss_fit=np.full(capacity,self.loss_cutoff,'i8')
        assert bind(lib,'ml_specialist_init_masked',[P,I]+[P]*6)(h,0,*map(ptr,self.loss_arrays()))==1
        self.callback=ROUTE(self.receive);assert bind(lib,'hg3_routes_bind',[P,ROUTE])(h,self.callback)==1
    def select(self,t):
        t=int(t)
        if self.last_decision_ms is not None and t<self.last_decision_ms:raise ValueError('reverse chronological source decision')
        self.last_decision_ms=t
        bundle=self.catalog.select(t);m=bundle.source_id
        if m==self.month:return
        if m<self.month:raise ValueError('reverse causal model bundle')
        weights,hashes=self.catalog.load_advisers(bundle)
        self.month=m;self.weights=weights;self.hashes=hashes;self.slots.fill(-1)
        self.fold_log.append(dict(month=m,source_id=m,available_ms=bundle.available_ms,first_decision_ms=t,first_offer=self.count,model_sha256=hashes))
    def receive(self,k,j,d,t,state,p):
        try:
            if k!=self.count or j!=d+1 or k>=len(self.frames):raise ValueError('dynamic adviser identity')
            r=self.v16.rows[-1]
            if r['d']!=d or r['dt']!=t:raise ValueError('stale source publication')
            self.select(t)
            if int(self.v16.month)!=self.month:raise ValueError('native / adviser source bundle mismatch')
            self.frame_month[k]=self.month
            out=self.frames[k:k+1];out['fill']=j
            if self.month>1:
                b=self.v12.rows.get(d);available=b is not None
                if available and (b['decision']!=d or b['dt']!=t):raise ValueError('V12 source identity')
                f=np.array([j],'i4');a=dict(f=f,x=np.asarray(r['x'][:140],'f4')[None,:],mask=np.asarray(r['mask'],'i4')[None,:],p=np.asarray(r['p'],'i1')[None,:])
                b12=dict(f=f,g=np.array([b['g'] if available else 0],'i4'),x=np.asarray(b['x'][160:220],'f4')[None,:] if available else np.zeros((1,60),'f4'),dc=np.asarray(b['x'][:160],'f4').reshape(1,2,80) if available else np.zeros((1,2,80),'f4'),available=np.array([available]))
                eligible=np.array([t>self.loss_cutoff],bool);values,valid=infer(a,b12,*self.weights,*self.loss_weights,eligible);out['value']=values;out['valid']=valid
                # Unchanged original nine-adviser equations.
                v=values[:,0];raw=v[:,:,3:31].reshape(1,2,7,4);direct=raw[:,:,:,0]+4*(raw[:,:,:,1]-.805011*raw[:,:,:,2])-.15*raw[:,:,:,3]
                a9=self.advice[k:k+1];a9[:,:,0]=np.tanh(direct[:,1]-direct[:,0]);a9[:,:,1]=(.65*(np.clip(v[:,1,1],0,1)-np.clip(v[:,0,1],0,1))+.35*np.tanh(v[:,1,0]-v[:,0,0]))[:,None];vv=values[:,1,:,2];a9[:,:,2]=(vv[:,1]-vv[:,0])[:,None];parent=a['p'][:,1];a9[:,:,3]=np.where(parent<0,0,2*parent-1)[:,None];a9[:,:,4]=np.tanh(v[:,1,31:38]-v[:,0,31:38]);self.groups[k]=b['g'] if available else -1
                if available:a9[:,:,5:]=v[:,0,None,52:56]
                # Original competition.cpp reservation state, independent of account slots.
                free=np.flatnonzero(self.slots<t);n=len(free);remain=min((int(x-t) for x in self.slots if x>=t),default=2**63-1);self.states[k]=-1 if n==0 else 6 if n==3 else (n-1)*3+(0 if remain<5000 else 1 if remain<15000 else 2)
                if n and int(r['original_policy_out'][28])>=0:self.slots[free[0]]=int(r['t'])+30000
                if eligible[0]:
                    # Identical original adviser assembly, independent loss-trained source predictions.
                    lv=values[:,2];raw=lv[:,:,3:31].reshape(1,2,7,4);direct=raw[:,:,:,0]+4*(raw[:,:,:,1]-.805011*raw[:,:,:,2])-.15*raw[:,:,:,3]
                    la9=self.loss_advice[k:k+1];la9[:,:,0]=np.tanh(direct[:,1]-direct[:,0]);la9[:,:,1]=(.65*(np.clip(lv[:,1,1],0,1)-np.clip(lv[:,0,1],0,1))+.35*np.tanh(lv[:,1,0]-lv[:,0,0]))[:,None];la9[:,:,2]=(lv[:,1,2]-lv[:,0,2])[:,None];la9[:,:,3]=np.where(parent<0,0,2*parent-1)[:,None];la9[:,:,4]=np.tanh(lv[:,1,31:38]-lv[:,0,31:38]);self.loss_groups[k]=self.groups[k];self.loss_states[k]=self.states[k]
                    if available:la9[:,:,5:]=lv[:,0,None,52:56]
                    self.loss_valid[k]=1
            C.memmove(p,out.ctypes.data,FRAME.itemsize);self.count+=1;return 1
        except Exception as e:self.error=repr(e);return 0
    def grow_storage(self,capacity):
        if capacity<len(self.frames):raise ValueError('cannot shrink forward evidence')
        if capacity==len(self.frames):return
        def extend(a,fill):
            out=np.full((capacity,)+a.shape[1:],fill,a.dtype);out[:len(a)]=a;return out
        self.frames=extend(self.frames,0);self.advice=extend(self.advice,np.nan);self.states=extend(self.states,-2);self.groups=extend(self.groups,-1);self.frame_month=extend(self.frame_month,0)
        self.loss_advice=extend(self.loss_advice,np.nan);self.loss_states=extend(self.loss_states,-2);self.loss_groups=extend(self.loss_groups,-1);self.loss_valid=extend(self.loss_valid,0);self.loss_fit=extend(self.loss_fit,self.loss_cutoff)
        # Each book owns its independent calibrated state; never replace loss
        # legacy rows with the Dual Ledger table during storage expansion.
        legacy=np.tile(np.array([0,1],'i1'),(capacity,1));legacy[:len(self.legacy)]=self.legacy;self.legacy=legacy
        loss_legacy=np.tile(np.array([0,1],'i1'),(capacity,1));loss_legacy[:len(self.loss_legacy)]=self.loss_legacy;self.loss_legacy=loss_legacy
    def loss_arrays(self):return self.loss_advice,self.loss_states,self.loss_groups,self.loss_legacy,self.loss_valid,self.loss_fit
    def native_arrays(self):return self.advice,self.states,self.groups,self.legacy
    def receipt(self,lib,h):
        x=np.zeros(9,'i8');assert bind(lib,'hg3_routes_counts',[P,P,I])(h,ptr(x),len(x))==1
        return dict(source_frames=self.count,model_sha256=self.hashes,valid_fields_by_book=self.frames['valid'].sum((0,2,3)).tolist(),native_publications=x[6:].tolist(),six_directed_forecast_maturity=x[:6].tolist(),no_new_fit=True,loss_model_sha256=self.loss_hashes,loss_fit_cutoff_ms=self.loss_cutoff,independent_loss_eligible=int(self.loss_valid.sum()),source_catalog=self.catalog.receipt(),folds=self.fold_log,offers_by_fold={str(m):int(np.sum(self.frame_month==m)) for m in range(1,10) if np.any(self.frame_month==m)})
