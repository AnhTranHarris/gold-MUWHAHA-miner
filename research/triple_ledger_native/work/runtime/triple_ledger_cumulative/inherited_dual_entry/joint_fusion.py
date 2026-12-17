"""Additive three-ledger learned decision closure, using original R99 solver.
No fitting at assembly time. All six independently corrected four-value
specialists retain their full output and native nine-source state geometry.
A separately learned Actual BUY/SELL residual consumes the six predictions;
profit/loss outputs are evidence, never orders or fixed vetoes.
"""
from dataclasses import dataclass
from types import MappingProxyType
import numpy as np
from r99_book_connection import SIDES, ORIGINS, immutable, arguments

PROVENANCE='independent-three-ledger-joint-residual-v1'
CALIBRATION_PROVENANCE='independent-native-joint-forward-calibration'

@dataclass(frozen=True)
class JointHead:
    side:int
    mode:int
    trained_before_ms:int
    weights:np.ndarray
    provenance:str=PROVENANCE

    def __post_init__(self):
        W=immutable(self.weights,'f4')
        if self.side not in (0,1) or self.mode not in (0,1) or W.ndim!=2 or W.shape[1]!=4 or not np.isfinite(W).all():raise ValueError('invalid independent joint head')
        object.__setattr__(self,'weights',W)

class JointFusion:
    def __init__(self, reciprocal):
        self.r=reciprocal;self.c=reciprocal.c
    def features(self,mode,side,i,state,pubs,heads,heads_cutoff):
        if side not in (0,1) or set(pubs)!=set(ORIGINS) or set(heads)!=set(SIDES):raise ValueError('all 54 origins and six corrected recipients required')
        now=int(self.c.dt[i]);cutoff=int(heads_cutoff)
        if cutoff>=now or cutoff<max(v.trained_before_ms for v in pubs.values()):raise ValueError('in-fit or foreign corrected recipients')
        own=(0,side)
        # Preserve the original own/peer geometry; append the complete 6x4
        # corrected forecast surface with stable book/side identities.
        base,_=self.r.features(mode,own,i,state,{o:pubs[o] for o in self.r.origins[own]})
        # Validate ALL original source identities, not just Actual's subset.
        for recipient in SIDES:
            if recipient!=own:self.r.features(mode,recipient,i,state,{o:pubs[o] for o in self.r.origins[recipient]})
        a=np.stack([heads[r] for r in SIDES])
        if a.shape!=(6,4) or not np.isfinite(a).all():raise ValueError('six complete four-value outputs required')
        return immutable(np.concatenate((base,a.reshape(-1))),'f4'),immutable(heads[own],'f4')
    def fit_arguments(self,mode,side,cutoff,forward,*,allow_empty=False):
        # Use only the genuine observed Actual directional target and the
        # original source counter/maturity/unknown masks. No invented labels.
        origin=((0,side,-1,0),'own');lane=self.c.lane(mode,origin,cutoff)
        ix,_,Y=lane['rows']['direct'];_,_,states,*_=self.c.source_book(mode,0,cutoff)
        X=[];targets=[];used=[]
        for i,y in zip(ix,Y):
            i=int(i);state=int(states[i]);v=forward(mode,i,state)
            if v is None:continue
            pubs,heads,trained=v
            f,base=self.features(mode,side,i,state,pubs,heads,trained)
            X.append(f);targets.append(y-base);used.append(i)
        if not used:
            if allow_empty:return (),None
            raise ValueError('no genuinely earlier-trained six-head publication and matured Actual target overlap')
        return tuple(used),arguments(self.r.fit_function,immutable(np.stack(X),'f4'),immutable(np.stack(targets),'f4'),180)
    def predict(self,mode,i,state,pubs,heads,cutoff,banks):
        if set(banks)!={0,1}:raise ValueError('two independent joint directional heads required')
        out={}
        for side in (0,1):
            f,base=self.features(mode,side,i,state,pubs,heads,cutoff);b=banks[side]
            if not isinstance(b,JointHead) or (b.side,b.mode,b.provenance)!=(side,mode,PROVENANCE) or b.trained_before_ms>=self.c.dt[i]:raise ValueError('invalid joint head provenance or causal clock')
            W=np.asarray(b.weights)
            if W.shape!=(len(f),4) or not np.isfinite(W).all():raise ValueError('joint four-value head geometry')
            out[side]=immutable(base+f@W)
        return MappingProxyType(out)
    def scores(self,mode,all_publications,joint):
        # Exact inherited R99 quality and cash arithmetic; learned directional
        # correction occurs upstream of scoring, not by new fixed rules.
        from v16_source import RATE
        quality=[]
        for s in (0,1):
            a=all_publications[((0,s,-1,0),'own')].values['economic'];v=all_publications[((1,s,-1,0),'own')].values['orientation']
            quality.append(self.c.math.reference_score(mode,joint[s],a,v))
        g=np.stack([joint[s] for s in (0,1)]);cash=g[:,0]+.25*(g[:,1]-RATE[mode]*g[:,2])-.15*g[:,3]
        return immutable(np.stack((quality,cash)))
