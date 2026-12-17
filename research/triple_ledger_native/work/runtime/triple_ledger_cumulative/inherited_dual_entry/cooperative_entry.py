"""Causal pre-fill consumer of the existing reciprocal R99 engine.

The original full-offer runner selects R99_unified, schedule 1. All ten
original variant results are retained for subsequent research; no averaging,
majority vote, loss veto, substitute scores, or authority promotion occurs.
Before cooperative training, absent predictions are explicit missing entries.
"""
from collections import Counter
from types import MappingProxyType
import numpy as np
from v16_source import CONFIG
from r99_book_connection import ORIGINS,SIDES

VARIANTS=tuple((mode,name) for mode in range(2) for name,*_ in CONFIG)
UNAVAILABLE=-2

class CooperativeEntry:
    def __init__(self,n,additional=None):
        self.r99=None;self.additional=additional;self.counts=Counter()
        # Complete candidate admission and direction, not just side switches.
        # -2 missing, -1 genuine no-entry, 0/1 genuine directional proposal.
        self.decisions=np.full((n,len(VARIANTS)),UNAVAILABLE,'i1')
        self.frontiers=np.full((n,2),-1,'i8')
    def grow_storage(self,n):
        if n<len(self.frontiers):raise ValueError('cannot shrink cooperative evidence')
        if n==len(self.frontiers):return
        a=np.full((n,self.decisions.shape[1]),UNAVAILABLE,'i1');a[:len(self.decisions)]=self.decisions;self.decisions=a
        a=np.full((n,2),-1,'i8');a[:len(self.frontiers)]=self.frontiers;self.frontiers=a
    def attach(self,r99):
        if self.r99 is not None:raise RuntimeError('duplicate cooperative source')
        self.r99=r99
    def __call__(self,port,h,k,d,t,state,parent,dual):
        self.counts['callbacks']+=1
        if self.frontiers[k,0]>=0:raise RuntimeError('duplicate entry publication')
        self.frontiers[k]=d,t
        if self.r99 is None:raise RuntimeError('ordinary R99 consumer not attached')
        result=self.r99.prefill_publication(d,t)
        if result is None:self.counts['no_current_source']+=1
        else:
            self.counts['current_source']+=1
            publications,candidates=result
            if publications:self.counts['forward_publications']+=1
            if candidates:
                self.counts['calibrated_candidate_queries']+=1
                for j,key in enumerate(VARIANTS):
                    if key in candidates:self.decisions[k,j]=candidates[key]
        # Preserve the complete original cooperative candidate, including its
        # admission decision. Only unavailable (-2) falls back to the protected
        # route; the native research journal never applies the candidate.
        selected=int(self.decisions[k,VARIANTS.index((1,'R99_unified'))])
        proposal=dual if selected==UNAVAILABLE else selected
        if selected!=UNAVAILABLE:self.counts['original_unified_candidate']+=1
        if selected!=UNAVAILABLE and (selected<0)!=(dual<0):self.counts['admission_difference_observed']+=1
        if self.additional is not None:
            # Existing test/research hook retains its own observer semantics.
            return self.additional(port,h,k,d,t,state,parent,dual)
        return proposal
    def receipt(self):
        return dict(self.counts,source_attached=self.r99 is not None,variant_columns=[list(x) for x in VARIANTS],missing_value=UNAVAILABLE,authority_promoted=False,fit_called=False)
