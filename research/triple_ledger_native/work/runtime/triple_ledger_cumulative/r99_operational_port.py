"""Use one real policy consumer for the original frozen source reference and
future independent native score publications. Observe only during assembly.
"""
from types import MappingProxyType
import numpy as np
from r99_live_book_port import NativeR99Port
from r99_chronological_assembly import FiveVariantRouter
from r99_book_connection import ORIGINS, SIDES
from v16_source import CONFIG
class OperationalR99Port(NativeR99Port):
    def __init__(self,*a,carry_store=None,**kw):
        super().__init__(*a,**kw);self.carry_store=carry_store;self.reference_router=None;self.native_router=None;self.reference_checks=0;self.reference_active=0;self.reference_fallback=0;self.last_publications=None;self._source_math=None
    def on_offer(self,source,row):
        # A previous publication must never leak into a newer decision.
        self.last_publications=None;self.last_candidate=None
        if self.reference_router is None:self.reference_router=FiveVariantRouter(source.core);self.native_router=FiveVariantRouter(source.core)
        now,t=int(row['dt']),int(row['t']);m=self.month;out=row['original_policy_out'].reshape(2,16)
        for mode in (0,1):
            pol=row['x'][618+86*mode+58:704+86*mode].reshape(2,7,2)
            th={name:None if source.fb[mode,m][11+k] else source.th[mode,m][11+k] for k,(name,*_) in enumerate(CONFIG)}
            r=self.reference_router.step(mode,now,t,int(row['p'][mode]),int(out[mode,2]),row['mask'],th,lambda st:pol[:,st,:])
            for k,(name,*_) in enumerate(CONFIG):
                if r[name]!=out[mode,11+k]:raise ValueError('original frozen reference consumer mismatch')
                self.reference_checks+=1
                if th[name] is None:self.reference_fallback+=1
                else:self.reference_active+=1
        super().on_offer(source,row)
    def prefill_publication(self,d,now):
        """Read only the current native reciprocal publication, without fitting.
        The original consumer has already validated all independent prior banks.
        """
        if self.last is None or self.last[0]!=d:return None
        row=self.source.rows[-1]
        if (int(row['d']),int(row['dt']))!=(d,now):raise ValueError('R99 prefill source frontier mismatch')
        pubs=self.last_publications or MappingProxyType({})
        candidates=self.last_candidate or MappingProxyType({})
        for (mode,state),p in pubs.items():
            if (p['mode'],p['state'],p['decision_ms'])!=(mode,state,now) or p['decision_index']!=len(self.source.rows)-1:raise ValueError('stale cooperative publication')
            if set(p['origin_forecasts'])!=set(ORIGINS):raise ValueError('incomplete 54-origin publication')
            if 'six_cooperative_values' in p and (set(p['six_cooperative_values'])!=set(SIDES) or p['cooperative_trained_before_ms']>=now):raise ValueError('invalid six-receiver publication')
            if 'scores' in p and (set(p.get('joint_actual_values',{}))!={0,1} or p['trained_before_ms']>=now or p['trained_before_ms']<p['cooperative_trained_before_ms']):raise ValueError('invalid integrated decision publication')
        expected={(mode,name) for mode in (0,1) for name,*_ in CONFIG}
        if candidates and (not set(candidates)<=expected or any(x not in (-1,0,1) for x in candidates.values())):raise ValueError('invalid original variant decisions')
        if candidates and not pubs:
            # Router can reject all offers with full slots without scoring; the
            # source still must be the current independently bound provider.
            if self.provider is None or any(x!=-1 for x in candidates.values()):raise ValueError('candidate lacks source evidence')
        return pubs,candidates
    def current_connection(self):
        if self.last is None:raise ValueError('no received query')
        d,req=self.last;v=self.source;m=self.month
        # Reuse the original immutable mathematical source and historical
        # banks; reconstruct only the newly received evidence frontier.
        if self._source_math is None:self._source_math=SourceMath()
        c=OperationalR99BookConnection(self.q[:d+2],m,v.rows,np.stack([v.th[k,m][9] for k in range(2)]),np.array([v.fb[k,m][9] for k in range(2)]),self.latest_records,complete_offer_journal=True,source_domain='live native received frontier',math=self._source_math)
        if c.missing_source:raise ValueError('unmatched live native ledger identity')
        return c,ReciprocalR99(c),req
    def consume_candidates(self,domains,*,authorized=False):
        """Deliver the complete original seven-state forward surface.

        Independent banks can publish before a cooperative bank or preceding
        calibration exists. This is necessary to create genuine out-of-fit
        teacher forecasts in the first eligible chronological fold. No
        missing learned value is manufactured and no route is evaluated
        without all six cooperative banks and genuine earlier calibration.
        The protected execution route remains independent.
        """
        if not authorized:raise PermissionError('independent prediction disabled during assembly')
        c,r,_=self.current_connection();i=len(c.d)-1;row=self.source.rows[-1];now,t=int(row['dt']),int(row['t']);out={};published={}
        if set(domains)!={0,1}:raise ValueError('both native schedules required')
        # Validate the entire earlier-trained domain before evaluating either
        # schedule. The first forecast fold does not require its own output
        # (a previously fitted cooperative bank or calibration) as input.
        for mode in (0,1):
            spec=domains[mode];banks=spec['banks'];coop=spec.get('cooperative_banks');th=spec.get('thresholds')
            expected={(mode,o,role) for o in ORIGINS for role in (('direct','economic') if c.lane_identity(o)[0]==0 else ('direct','economic','orientation'))}
            if not expected.issubset(banks):raise ValueError('incomplete independent R99 origin bank set')
            for key in expected:
                banks[key].validate(key[1],mode,key[2],now,require_corrected=c.has_true_masks)
            if coop is not None:
                if set(coop)!=set(SIDES):raise ValueError('incomplete independent cooperative bank set')
                for receiver,bank in coop.items():
                    if (bank.receiver,bank.mode,bank.basis_domain,bank.provenance)!=(receiver,mode,'native-nine-source','independent-native-cooperative') or bank.trained_before_ms>=now:raise ValueError('foreign or immature cooperative bank')
            joint=spec.get('joint_banks')
            if joint is not None:
                from inherited_dual_entry.joint_fusion import JointHead,PROVENANCE
                if coop is None or set(joint)!={0,1} or any(not isinstance(b,JointHead) or (b.side,b.mode,b.provenance)!=(side,mode,PROVENANCE) or b.trained_before_ms>=now for side,b in joint.items()):raise ValueError('missing independent three-ledger joint directional bank')
            if th is not None:
                if coop is None or joint is None or spec.get('provenance')!='independent-native-joint-forward-calibration' or spec.get('thresholds_trained_before_ms',now)>=now:raise ValueError('missing independent earlier calibration')
            elif spec.get('provenance')!='independent-native-forward-publication':
                raise ValueError('unqualified independent forward publication domain')
        # Roll back observer-only capacity state on any invalid provider result.
        before=self.native_router.slots.copy();last=self.native_router.last.copy()
        try:
            for mode in (0,1):
                spec=domains[mode];th=spec.get('thresholds');coop=spec.get('cooperative_banks');joint=spec.get('joint_banks');surfaces={}
                def surface(st):
                    if st in surfaces:return surfaces[st]
                    pub={o:c.adaptive_publication(mode,o,i,st,spec['banks'],authorized=True) for o in ORIGINS}
                    entry={'origin_forecasts':MappingProxyType(pub),'month':self.month,'decision_index':i,'decision_ms':now,'state':st,'mode':mode}
                    if coop is not None:
                        got=r.candidate_scores(mode,i,st,pub,coop)
                        heads=got['all_receiver_direct_values']
                        cutoff=max([p.trained_before_ms for p in pub.values()]+[b.trained_before_ms for b in coop.values()])
                        entry.update(six_cooperative_values=heads,cooperative_trained_before_ms=cutoff)
                        if joint is not None:
                            from inherited_dual_entry.joint_fusion import JointFusion
                            fusion=JointFusion(r);values=fusion.predict(mode,i,st,pub,heads,cutoff,joint)
                            scores=fusion.scores(mode,pub,values)
                            entry.update(scores=scores,joint_actual_values=values,trained_before_ms=max(cutoff,*[b.trained_before_ms for b in joint.values()]))
                            surfaces[st]=scores
                        else:
                            # Collect genuine earlier six-head forecasts for
                            # joint training; do not mislabel them as a combined decision.
                            surfaces[st]=None
                    else:
                        # Raw, independently produced origin predictions are
                        # genuine cooperative-teacher inputs; absent joint
                        # predictions remain absent, never numeric fallback.
                        surfaces[st]=None
                    published[mode,st]=MappingProxyType(entry)
                    return surfaces[st]
                # Calibration requires EVERY original reservation state, not
                # merely the states visited by the five current routers.
                # The sink receives the same immutable predictions used by the
                # router, keyed by month, ordinal, schedule, state and origin.
                if self.publication_sink is not None:
                    for st in range(7):surface(st)
                if th is not None:
                    ans=self.native_router.step(mode,now,t,int(row['p'][mode]),int(row['original_policy_out'].reshape(2,16)[mode,2]),row['raw_mask'],th,surface)
                    out.update({(mode,k):v for k,v in ans.items()})
                elif self.publication_sink is None:
                    raise ValueError('independent uncalibrated forecast requires a publication sink')
        except BaseException:
            self.native_router.slots[:]=before;self.native_router.last[:]=last;raise
        self.last_publications=MappingProxyType(published)
        return MappingProxyType(out)
    def receipt(self):
        r=super().receipt();r.update(five_variant_reference_checks=self.reference_checks,active_reference_checks=self.reference_active,original_fallback_checks=self.reference_fallback,chronological_store_bound=self.carry_store is not None,native_future_provider_bound=self.provider is not None)
        return r

from r99_book_connection import R99BookConnection,SourceMath,immutable
from r99_reciprocal_runtime import ConnectedR99V16,ReciprocalR99
class OperationalR99BookConnection(R99BookConnection):
    """Direct labels cannot be available in an entry-time 120s window when
    their original embargo is 125s. The additive direct residual uses the
    maturity clock, not a shorter embargo or a future quote. Original
    economic/orientation windows and original source arithmetic are unchanged.
    """
    def direct_update_rows(self,mode,origin,decision_index):
        if not 0<=decision_index<len(self.d):raise ValueError('invalid decision')
        now=int(self.dt[decision_index]);a=self.lane(mode,origin,now);ix,X,Y=a['rows']['direct'];b,s=a['source_book'];_,_,_,_,branch_ready,_,_=self.source_book(mode,b,now)
        ready=np.maximum(branch_ready[ix],self.ready[b,ix,s]);r,rs,t,ts=origin[0]
        if t>=0:ready=np.maximum(ready,np.maximum(self.ready[r,ix,rs],self.ready[t,ix,ts]))
        keep=(ready>now-120000)&(ready<now)&(ix<decision_index)
        return immutable(ix[keep]),immutable(X[keep]),immutable(Y[keep]),immutable(ready[keep])
    def prior_update_arguments(self,mode,origin,role,decision_index,bank,state=None):
        if role!='direct':return super().prior_update_arguments(mode,origin,role,decision_index,bank,state)
        if state not in range(7):raise ValueError('reservation state')
        now=int(self.dt[decision_index]);W,G=bank.validate(origin,mode,role,now,require_corrected=self.has_true_masks);_,X,Y,_=self.direct_update_rows(mode,origin,decision_index);_,s=self.lane_identity(origin)
        x=self.math.r['statefeat'](self.native_basis[s][decision_index:decision_index+1],np.array([state]))[0]
        return self.math.history._update_signature.bind(X,W,immutable(x),np.arange(len(X)),Y,G)

class OperationalR99V16(ConnectedR99V16):
    def connect_native_books(self,q,month,records,cutoff_ms):
        if getattr(self,'r99_port',None) is not None:
            records=self.r99_port.finalize_records(records,len(q)-1)
        self.r99_connection=OperationalR99BookConnection(q,month,self.rows,np.stack([self.th[m,month][9] for m in range(2)]),np.array([self.fb[m,month][9] for m in range(2)]),records,complete_offer_journal=True,source_domain='ordinary native nine-source offer callbacks + native Actual/Profit/Loss books')
        self.r99_reciprocal=ReciprocalR99(self.r99_connection);r=self.r99_connection.receipt(cutoff_ms)
        r.update(native_source_query_deliveries=sum(self.r99_query_count.values()),nonempty_query_origins=len(self.r99_query_count),fit_called=False,authority_changed=False)
        if getattr(self,'r99_port',None) is not None:r.update(self.r99_port.receipt())
        return r
