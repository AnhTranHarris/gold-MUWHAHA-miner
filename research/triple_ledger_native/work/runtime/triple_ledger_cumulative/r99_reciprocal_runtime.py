"""R99 operational recipient attachment. Original protected policy remains active.

The added joint direct-value head is a *new* Triple Ledger cooperative
extension, not an original R99 trained model. It consumes independently
trained, chronological, source-identified forecasts through the original
ridge learner and 4-output policy-value contract. No fixed loss veto, no
profit weights copied to loss, no training or activation in assembly.
"""
from dataclasses import dataclass
from types import MappingProxyType
from collections import Counter
import numpy as np
from r99_book_connection import R99BookConnection,SourceMath,ORIGINS,SIDES,LANES,immutable,arguments,Publication,ROOT
from v16_stream_exact import StreamingV16
from v16_source import RATE
from v16_frozen_domain import validated_mask

class ConnectedR99V16(StreamingV16):
    """Ordinary V16 callback with lossless source-provenance and query publication.
    Frozen decisions, original branch teaching and source-state arithmetic are
    identical to the inherited implementation. New recipients are observe-only.
    """
    def reset(self,m):
        super().reset(m);self.r99_query_count=Counter();self.r99_connection=None
    def policy(self,m,d,dt,t,mask,p,x):
        raw=validated_mask(mask);out=super().policy(m,d,dt,t,mask,p,x)
        row=self.rows[-1];assert row['d']==d;row['raw_mask']=immutable(raw,'i4');row['original_policy_out']=immutable(out,'i4')
        # Every source callback has a real recipient address.  No fabricated
        # bank or future evidence is invoked here; current quote provenance is
        # recorded once and shared immutably by all independently keyed origins.
        for origin in ORIGINS:self.r99_query_count[origin]+=1
        if getattr(self,'r99_port',None) is not None:self.r99_port.on_offer(self,row)
        return out
    def connect_native_books(self,q,month,records,cutoff_ms):
        self.r99_connection=R99BookConnection(q,month,self.rows,np.stack([self.th[m,month][9] for m in range(2)]),np.array([self.fb[m,month][9] for m in range(2)]),records,complete_offer_journal=True,source_domain='ordinary native nine-source offer callbacks + native Actual/Profit/Loss books')
        self.r99_reciprocal=ReciprocalR99(self.r99_connection);r=self.r99_connection.receipt(cutoff_ms)
        r.update(native_source_query_deliveries=sum(self.r99_query_count.values()),nonempty_query_origins=len(self.r99_query_count),fit_called=False,authority_changed=False)
        if getattr(self,'r99_port',None) is not None:r.update(self.r99_port.receipt())
        return r

@dataclass(frozen=True)
class CooperativeHead:
    """Future learned direct-value correction for one receiver. Not supplied
    by the old frozen dual-ledger bank; all 6 heads remain independent."""
    receiver: tuple
    mode: int
    trained_before_ms: int
    width: int
    weights: np.ndarray
    basis_domain: str
    provenance: str

class ReciprocalR99:
    def __init__(self,connection):
        self.c=connection;self.origins={r:tuple(o for o in ORIGINS if o[0][:2]==r) for r in SIDES}
        assert all(len(v)==9 for v in self.origins.values())
        self.fit_function=self.c.math.r['fit']
    def features(self,mode,receiver,i,state,pubs):
        """Use exact original statefeat plus 9 own/peer forecast publications.
        Only strictly earlier-trained forecasts at the same query/state are
        legal. The loss publication contains adverse objective, not a direct
        order signal. An absent forecast is an absent input, never numeric 0.
        """
        if state not in range(7) or receiver not in SIDES:raise ValueError('receiver or state')
        keys=self.origins[receiver]
        if set(pubs)!=set(keys):raise ValueError('incomplete independent own/peer forecast publication set')
        now=int(self.c.dt[i]);basis=self.c.native_basis[receiver[1]][i];a=[self.c.math.r['statefeat'](basis[None,:],np.array([state]))[0]];baseline=None
        for o in keys:
            v=pubs[o]
            if not isinstance(v,Publication) or (v.mode,v.origin,v.decision_index,v.decision_ms,v.state)!=(mode,o,i,now,state) or v.trained_before_ms>=now:raise ValueError('foreign, in-fit or immature publication')
            b,_=self.c.lane_identity(o);roles=('direct','economic') if b==0 else ('direct','economic','orientation')
            if set(v.values)!=set(roles):raise ValueError('incomplete forecast head set')
            for role in roles:
                w=np.asarray(v.values[role]);n={'direct':4,'economic':2,'orientation':1}[role]
                if w.shape!=(n,) or not np.isfinite(w).all():raise ValueError('invalid published forecast')
                a.append(w)
            if o==((receiver[0],receiver[1],-1,0),'own'):baseline=v.values['direct']
        assert baseline is not None
        return immutable(np.concatenate(a),'f4'),immutable(baseline,'f4')
    def fit_arguments(self,mode,receiver,cutoff_ms,forward_publications):
        """Bind the original ridge solver to matured direct-value residuals.
        Forecasts MUST be genuine out-of-fit predictions from independent native
        banks. This is the added cooperative learner, not a source-frozen model.
        """
        origin=((receiver[0],receiver[1],-1,0),'own');lane=self.c.lane(mode,origin,cutoff_ms);ix,X,Y=lane['rows']['direct'];stop,co,st,chosen,rd,unknown,compared=self.c.source_book(mode,receiver[0],cutoff_ms);x=[];y=[];used=[]
        for i,target in zip(ix,Y):
            i=int(i);state=int(st[i]);key=(mode,i,state,receiver)
            if key not in forward_publications:continue
            f,base=self.features(mode,receiver,i,state,forward_publications[key]);x.append(f);y.append(target-base);used.append(i)
        if not used:raise ValueError('genuine independent out-of-fit publications unavailable')
        return immutable(used,'i8'),arguments(self.fit_function,immutable(np.stack(x),'f4'),immutable(np.stack(y),'f4'),180)
    def prediction(self,mode,receiver,i,state,pubs,bank):
        f,base=self.features(mode,receiver,i,state,pubs);now=int(self.c.dt[i])
        if (bank.receiver,bank.mode,bank.width,bank.basis_domain,bank.provenance)!=(receiver,mode,len(f),'native-nine-source' if self.c.has_true_masks else 'original-frozen-basis','independent-native-cooperative') or bank.trained_before_ms>=now:raise ValueError('invalid cooperative model provenance')
        W=immutable(bank.weights,'f8')
        if W.shape!=(len(f),4) or not np.isfinite(W).all():raise ValueError('cooperative four-value bank geometry')
        return immutable(base+f@W)
    def candidate_scores(self,mode,i,state,all_publications,cooperative_banks):
        """Future diagnostic score consumer, original seven-state R99 score
        arithmetic. All six receiver heads are evaluated before the candidate
        score is emitted. No direct loss veto, no arbitrary weights or votes.
        No calls to actual order-admission API. Current protected fallback is
        preserved separately by ConnectedR99V16.policy().
        """
        if set(cooperative_banks)!=set(SIDES) or set(all_publications)!=set(ORIGINS):raise ValueError('all six specialists and 54 origins required')
        adjusted={r:self.prediction(mode,r,i,state,{o:all_publications[o] for o in self.origins[r]},cooperative_banks[r]) for r in SIDES}
        scores=[]
        for s in range(2):
            a=all_publications[((0,s,-1,0),'own')].values['economic'];v=all_publications[((1,s,-1,0),'own')].values['orientation'];scores.append(self.c.math.reference_score(mode,adjusted[0,s],a,v))
        return {'candidate_scores':immutable(scores,'f8'),'all_receiver_direct_values':MappingProxyType(adjusted),'authority_changed':False,'experimental_native_cooperation':True}
    def forward_plan(self,mode,i,state,banks,cooperative_banks):
        """Bind the full originating and receiving forecast chain before
        execution; missing independent bank means a missing dependency, not
        a zero forecast or the historical profit bank copied to loss."""
        if set(cooperative_banks)!=set(SIDES):raise ValueError('all six independent cooperative banks required')
        if not 0<=i<len(self.c.d) or state not in range(7):raise ValueError('invalid native query')
        return MappingProxyType({o:self.c.adaptive_forecast_arguments(mode,o,i,state,banks) for o in ORIGINS})
    def forward(self,mode,i,state,banks,cooperative_banks,*,authorized=False):
        """Entire future prediction chain, no route or order authority. The
        assembly driver never authorizes this operation or calls fit/residual."""
        if not authorized:raise PermissionError('forward adaptive inference disabled during assembly')
        self.forward_plan(mode,i,state,banks,cooperative_banks)
        pubs={o:self.c.adaptive_publication(mode,o,i,state,banks,authorized=True) for o in ORIGINS}
        return self.candidate_scores(mode,i,state,pubs,cooperative_banks)
    def policy_variants(self,mode,i,state,all_publications,cooperative_banks):
        """Expose both original policy score surfaces; selection/calibration
        remains the exact original preceding-fold policy function."""
        r=self.candidate_scores(mode,i,state,all_publications,cooperative_banks)
        g=np.stack([r['all_receiver_direct_values'][0,s] for s in range(2)])
        cash=g[:,0]+.25*(g[:,1]-RATE[mode]*g[:,2])-.15*g[:,3]
        return immutable(np.stack([r['candidate_scores'],cash]))
    def original_router_arguments(self,mode,a,parent,scores,threshold,*,fit_before_ms,decision_first_ms):
        """Exact original unified competition callable for candidate reference
        routing, requiring actual forward score surface and earlier thresholds.
        Never changes the protected live policy in this assembly build.
        """
        if fit_before_ms>=decision_first_ms or scores.shape!=(len(parent),7,2) or not np.isfinite(scores).all() or np.asarray(threshold).shape!=(2,):raise ValueError('invalid chronological reference routing inputs')
        return arguments(self.c.math.p['uroute'],a,parent,scores,threshold,1)
