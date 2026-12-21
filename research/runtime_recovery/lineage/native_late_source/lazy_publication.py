"""Received-only query publication. Frozen research execution has no bound
independent prediction provider; do not calculate unused corrected bases or
instantiate 54 Query objects per eligible schedule. Preserve all addresses,
state eligibility and on-demand exact original source formulas.
"""
from collections.abc import Mapping
from types import MappingProxyType
from r99_book_connection import ORIGINS,R99BookConnection,immutable
from r99_live_book_port import Query
class LazyQueries(Mapping):
    def __init__(self,source,row,states,i):
        self.source=source;self.d=row['d'];self.now=row['dt'];self.i=i;self.states=states;self.basis={};self.direct={};self.materialized=0
    def __len__(self):return len(self.states)*len(ORIGINS)
    def __iter__(self):return ((md,o) for md in self.states for o in ORIGINS)
    def __getitem__(self,k):
        md,o=k
        if md not in self.states or o not in ORIGINS:raise KeyError(k)
        row=self.source.rows[-1]
        if row['d']!=self.d or row['dt']!=self.now:raise RuntimeError('expired source publication')
        _,s=R99BookConnection.lane_identity(o);st=self.states[md]
        if s not in self.basis:self.basis[s]=immutable(self.source.corrected_basis(row['x'][:140],row['raw_mask'],s)[0])
        if (st,s) not in self.direct:self.direct[st,s]=immutable(self.source.r['statefeat'](self.basis[s][None,:],st)[0])
        self.materialized+=1
        return Query(self.d,self.i,self.now,st,md,o,self.basis[s],self.direct[st,s])
class Publication:
    def __init__(self):self.calls=0;self.addresses=0;self.materialized=0;self.previous=None
    def offer(self,source,row):
        port=source.r99_port
        # A future learned provider requires the separately validated native
        # adaptive contract, not the old Python historical row archive.
        if port.provider is not None or port.publication_sink is not None:raise RuntimeError('unqualified independent R99 provider in frozen source candidate')
        if port._finalized or source.month!=port.month:raise RuntimeError('V16 received authorization')
        if self.previous is not None:self.materialized+=self.previous.materialized
        d,now=row['d'],row['dt'];assert int(port.q['t'][d])==now
        port.source=source;port.latest_records=port.snapshot(d,now);port.ready_rows+=len(port.latest_records);port.calls+=1
        states={}
        if row['t']-now<=2000:
            for md in (0,1):
                st=port.state(row['pre'][1,md],now)
                if st>=0:
                    states[md]=st
                    port.delivered.update((md,o) for o in ORIGINS)
        self.previous=LazyQueries(source,row,states,len(source.rows)-1)
        port.last=(d,self.previous);port._query_count+=len(self.previous)
        port.last_publications=None;port.last_candidate=None;port.offer_history.append(row)
        self.calls+=1;self.addresses+=len(self.previous)
    def receipt(self):
        return dict(calls=self.calls,available_query_addresses=self.addresses,materialized_queries=self.materialized+(self.previous.materialized if self.previous else 0),duplicate_reference_router_in_production=False,authorized_independent_provider=False)
