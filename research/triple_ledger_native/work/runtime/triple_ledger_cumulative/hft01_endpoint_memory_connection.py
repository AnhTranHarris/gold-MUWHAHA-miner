"""HFT01 native per-path endpoint-bounded policy and chronological memory.
Original policy arithmetic unchanged. Caller must supply genuine model bank and
gates; synthetic forecasts are permitted only for explicit interface witnesses.
Reference exits and memory are not Actual cash or active trading authority.
"""
from hft01_07_learner_connection import HFT1Receiver,H1,lib,W,P,I,ptr,np,native_one_batch

BOUNDED={loss:lib(W/f'hft01_endpoint_{kind}.so',{'replay_bounded':[P,I,P,P,I]+[P]*6+[I,I,P,P,P]}) for loss,kind in ((False,'signed'),(True,'loss'))}

def replay_bounded(q,z,ends,pred,policy,threshold,loss=False):
    f=np.ascontiguousarray(z['f'],'i4');s=np.ascontiguousarray(z['s'],'i1');ends=np.ascontiguousarray(ends,'i4')
    off=np.ascontiguousarray(z['off'],'i8');x=np.ascontiguousarray(z['x'],'f4');o=np.ascontiguousarray(z['o'],'i4')
    if len(ends)!=len(f) or len(s)!=len(f) or len(off)!=len(f)+1 or off[0]!=0 or off[-1]!=len(o) or np.any(np.diff(off)<0) or x.shape!=(len(o),96):raise ValueError('Invalid path layout')
    if np.any(f<0) or np.any(ends<=f) or np.any(ends>len(q)) or np.any((s!=0)&(s!=1)):raise ValueError('Invalid observation frontier or side')
    for i in range(len(f)):
        obs=o[off[i]:off[i+1]]
        if len(obs) and (obs[0]<=0 or np.any(np.diff(obs)<=0) or f[i]+int(obs[-1])>=ends[i]):raise ValueError('Observation beyond own path endpoint')
    fam,mat,mode,mem=H1[loss].MODES[policy];p,a=pred[fam,'matrix' if mat else 'direct'];p=np.ascontiguousarray(p,'f4');a=np.ascontiguousarray(a,'i1');thr=np.ascontiguousarray(np.broadcast_to(threshold,(4,)),'f4')
    if p.shape!=(len(o),) or a.shape!=(len(o),) or not np.isfinite(p).all() or not np.isfinite(thr).all() or np.any((a<0)|(a>10)):raise ValueError('Invalid forecast interface')
    out=np.full(len(f),-1,'i4');diag=np.zeros(4,'i8');BOUNDED[loss].replay_bounded(ptr(q),len(q),ptr(f),ptr(s),len(f),*map(ptr,(off,x,o,p,a,thr)),mode,mem,ptr(out),ptr(diag),ptr(ends));return out,diag

class HFT1EndpointReceiver(HFT1Receiver):
    def policy_lane(self,key,models,gates,frontier_ms):
        if models is None or gates is None:raise ValueError('Explicit original or authorized book-specific bank and gates required')
        lane=self.lanes[key];b,_=lane['teacher'];ps=[v for v in lane['paths'] if self.q['t'][v['p']['ready']]<frontier_ms]
        if not ps:return {}
        ps=sorted(ps,key=lambda v:(int(v['p']['meta']['fill']),tuple(v['p']['meta']['identity'])))
        z=native_one_batch([v['objective'] for v in ps]);ends=np.array([v['p']['end'] for v in ps],'i4');q=self.q[:max(ends)];pred,_=H1[b==2].predict(z,models)
        return {name:replay_bounded(q,z,ends,pred,name,gates[name],b==2) for name in H1[b==2].MODES}
    def connect(self):
        d=super().connect();d.update(endpoint_bounded_lane_policy_available=True,frozen_bank_recovered=False);return d
