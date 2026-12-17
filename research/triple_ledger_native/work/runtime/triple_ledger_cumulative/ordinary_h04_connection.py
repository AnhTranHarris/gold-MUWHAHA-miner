"""Ordinary native H04 source and independent actual/profit/loss consumers.
Retain original source side, feature clock, outcome and provenance as references.
No new action authority, actual account mutation or fitting.
"""
from dataclasses import dataclass
from h04_pretraining import H04Source,FAMILIES,SCHEDULES
from ordinary_h03_connection import H03NativeRecipients
from v12_book_inputs import ro

@dataclass(frozen=True)
class H04LearnerInput:
    recipient:tuple
    source_family:str
    source_origin:str
    source_month:int
    source_side:int
    native_identity:object
    source_event:int
    source_features:object
    source_outcomes:object
    source_action_identity:object
    own_book_evidence:object
    peer_book_evidence:object
    own_signed_cash:int
    own_objective_value:int
    peer_signed_cash:object
    ready:int

class H04Recipients(H03NativeRecipients):
    def learner_inputs(self,key,cutoff):
        # Separate source action-value targets and native book-specific outcomes.
        # Maximum Loss severity is distinct from signed economic cash; no synthetic
        # opposite-side Actual settlement or source TP proxy becomes account cash.
        for row in self.read(key,cutoff):
            ref=row.reference;own=row.own;peer=row.peer;cash=int(own[9]);assert tuple(own[4:6])==key[:2]
            yield H04LearnerInput(key,ref.family,ref.origin,ref.month,ref.side,row.identity,ref.event,ref.features,ref.labels,ref.extra,own,peer,cash,-cash if key[0]==2 else cash,None if peer is None else int(peer[9]),row.ready)

def connect_h04_native(lib,h,book,raw,month,cutoff,witness_limit=None,delivery_sink=None,source_sink=None):
    source=H04Source(raw,month);receiver=H04Recipients(lib,h,book,cutoff,witness_limit,delivery_sink);receiver.source_sink=source_sink
    anchors=set(receiver.byfill);stats=[]
    for origin in SCHEDULES:stats.append((origin,source.replay(origin,cutoff,receiver.receive,anchors)))
    stats.append(('source',source.replay('source',cutoff,receiver.receive)))
    result=receiver.receipt();result['source_scenarios']=dict(stats)
    return source,receiver,result
