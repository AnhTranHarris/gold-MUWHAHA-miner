"""Live R99 read-only received-frontier port. No fitting or trade authority.
Reads native ledger rows without calling the mutex-taking event API inside the
source callback. Independent learned banks must be supplied by a later explicitly
authorized training stage; assembly never invents them or applies residual updates.
"""
import ctypes as C
from collections import Counter
from dataclasses import dataclass
from types import MappingProxyType
import numpy as np
from r99_book_connection import R99BookConnection,ORIGINS,immutable
from v16_source import CONFIG,RATE
from r99_reciprocal_runtime import ReciprocalR99
from plerci_sequence_connection import gaps,cash

@dataclass(frozen=True)
class Query:
    decision: int
    ordinal: int
    timestamp_ms: int
    state: int
    mode: int
    origin: tuple
    economic: np.ndarray
    direct: np.ndarray

class NativeR99Port:
    def __init__(self,engine,handle,q,month,f,s):
        self.engine=engine;self.handle=handle;self.q=q;self.month=month
        self.anchor={ (int(a),int(b)):i for i,(a,b) in enumerate(zip(f,s)) }
        if len(self.anchor)!=len(f):raise ValueError('ambiguous native anchor identity')
        self.gap=gaps(q);self.calls=0;self.delivered=Counter();self.ready_rows=0;self.last=None;self.latest_records=();self.source=None;self._query_count=0;self.provider=None;self.publication_sink=None;self.candidate_slots=np.full((2,5,3),-1,'i8');self.last_candidate=None
        P=C.c_void_p;I=C.c_int
        for name,args in [('dl41_count',[P]),('ml_count',[P]),('dl41_read',[P,P,I]),('ml_read',[P,P,I])]:
            fn=getattr(engine,name);fn.argtypes=args;fn.restype=I
        self._times=np.ascontiguousarray(q['t']);self._snapshot_cursor=0;self._snapshot_records=[];self._snapshot_d=-1;self._snapshot_ms=-1;self._native_rows_read=0;self._finalized=False;self._terminal_only=0
        self._matured_reader=getattr(engine,'r99_read_matured',None)
        if self._matured_reader is not None:
            self._matured_reader.argtypes=[P,I,I,P,P,I];self._matured_reader.restype=I
            self._read_dual=np.empty((512,23),'i8');self._read_loss=np.empty_like(self._read_dual)
    def snapshot(self,d,now):
        """Consume each mature native anchor once; original cash/clock semantics.

        Both native ledgers append in quote/fill order. A row's eligible exits
        are final once the strict 32-second witness precedes this decision;
        a subsequent exit cannot enter the original window.
        """
        n=self.engine.dl41_count(self.handle)
        if n<0 or n!=self.engine.ml_count(self.handle):raise ValueError('native ledger count mismatch')
        if d<self._snapshot_d or now<self._snapshot_ms or n<self._snapshot_cursor:
            raise ValueError('nonchronological native ledger frontier')
        self._snapshot_d=d;self._snapshot_ms=now
        if n==self._snapshot_cursor or d==0:return self._snapshot_records
        if self._matured_reader is None:
            # Compatibility with older native binaries: transform only the
            # previously unconsumed matured rows from the original exports.
            a=np.empty((n,23),'i8');l=np.empty_like(a)
            if not self.engine.dl41_read(self.handle,a.ctypes.data,n) or not self.engine.ml_read(self.handle,l.ctypes.data,n):raise ValueError('native ledger read failed')
            a=a[self._snapshot_cursor:];l=l[self._snapshot_cursor:]
            self._native_rows_read+=n
            batches=((a,l),)
        else:
            def receive():
                while True:
                    k=self._matured_reader(self.handle,self._snapshot_cursor,d,self._read_dual.ctypes.data,self._read_loss.ctypes.data,len(self._read_dual))
                    if k<0 or k>len(self._read_dual):raise ValueError('native matured ledger read failed')
                    if not k:break
                    self._native_rows_read+=k
                    yield self._read_dual[:k],self._read_loss[:k]
                    if k<len(self._read_dual):break
            batches=receive()
        rows=[];times=self._times[:d+1]
        for a,l in batches:
            if not np.array_equal(a[:,:13],l[:,:13]):raise ValueError('native ledger identity mismatch')
            count=0
            for u,v in zip(a,l):
                f,s=int(u[0]),int(u[2]);tid=self.anchor[f,s]
                if f>=d:break
                rd=int(np.searchsorted(times,times[f]+32000,'right'))
                if rd>=d or times[rd]>=now:break
                count+=1
                e=int(u[6])
                if f<e<rd and self.gap[e]==self.gap[f]:
                    c=int(cash(self.q,f,e,s));assert c==int(u[8]) and c*int(u[3])==int(u[9]);rows.append(dict(identity=(tid,0,s),fill=f,exit=e,ready=rd,cash=c))
                for b,z in ((1,u),(2,v)):
                    if not z[22] or not f<int(z[10])<rd:continue
                    for sd in (0,1):
                        e=int(z[19+sd]);assert f+2<=e<int(z[10]) and times[e]<=times[f]+30000 and self.gap[e]==self.gap[f]
                        c=int(cash(self.q,f,e,sd));assert c==int(z[17+sd]);rows.append(dict(identity=(tid,b,sd),fill=f,exit=e,ready=rd,cash=c))
            if self._matured_reader is not None and count!=len(a):raise ValueError('native reader exposed an immature record')
            self._snapshot_cursor+=count
        self._snapshot_records.extend(rows)
        return self._snapshot_records

    def finalize_records(self, records, frontier):
        """Close the same native receiver at the ordinary execution frontier.

        An anchor can mature after the last source offer. Its final witness
        must reach the monthly teacher population exactly once. This method
        reconciles the already received records with the genuine final native
        book export; it never adds a simulated or unobserved outcome.
        """
        if self._finalized:raise ValueError('native R99 receiver already finalized')
        if frontier!=len(self.q)-1 or frontier<self._snapshot_d:raise ValueError('invalid final native frontier')
        final={}
        for r in records:
            key=tuple(r['identity'])
            if key in final:raise ValueError('duplicate terminal native ledger identity')
            if not 0<=r['fill']<r['exit']<r['ready']<=frontier:raise ValueError('terminal record beyond received frontier')
            final[key]=r
        live={}
        for r in self._snapshot_records:
            key=tuple(r['identity'])
            if key in live or key not in final or r!=final[key]:raise ValueError('live and terminal native records disagree')
            live[key]=r
        self._terminal_only=len(final)-len(live)
        # Retain the original final native book order, not dict insertion from
        # intermediate callbacks. The result feeds the original carry writer.
        self._snapshot_records[:]=[dict(r) for r in records]
        self.latest_records=self._snapshot_records
        self._finalized=True
        return tuple(self._snapshot_records)
    @staticmethod
    def state(slots,now):
        available=int(np.sum(slots<now));remain=int(np.min(slots[slots>=now]-now)) if available<3 else 0
        return -1 if not available else 6 if available==3 else (available-1)*3+(0 if remain<5000 else 1 if remain<15000 else 2)
    def on_offer(self,source,row):
        if self._finalized:raise ValueError('native R99 receiver already finalized')
        self.source=source;d,now=int(row['d']),int(row['dt']);assert self.q['t'][d]==now
        # All inputs are received at this actual callback. Same observed features,
        # independently addressed to each recipient/teacher origin and schedule.
        i=len(source.rows)-1;self.latest_records=self.snapshot(d,now);self.ready_rows+=len(self.latest_records);self.calls+=1
        basis=[immutable(source.corrected_basis(row['x'][:140],row['raw_mask'],s)[0]) for s in (0,1)]
        requests={}
        for m in range(2):
            st=self.state(row['pre'][1,m],now)
            if st<0 or row['t']-now>2000:continue
            direct=[immutable(source.r['statefeat'](x[None,:],st)[0]) for x in basis]
            for origin in ORIGINS:
                _,s=R99BookConnection.lane_identity(origin);key=(m,origin);requests[key]=Query(d,i,now,st,m,origin,basis[s],direct[s]);self.delivered[key]+=1
        self.last=(d,MappingProxyType(requests));self._query_count+=len(requests)
        # Explicit future shadow-prediction consumer.  No assembly code binds
        # this provider, and even a future provider cannot affect protected out.
        if self.provider is not None:
            self.last_candidate=self.consume_candidates(self.provider(d,now),authorized=True)
            if self.publication_sink is not None:
                self.publication_sink(self.month,d,i,now,self.last_candidate,self.last_publications)
    def current_connection(self):
        if self.last is None:raise ValueError('no received query')
        d,req=self.last;v=self.source;m=self.month
        # Only the native callback-provided next-fill clock is used by the
        # inherited capacity arithmetic. Every economic label precedes d.
        c=R99BookConnection(self.q[:d+2],m,v.rows,np.stack([v.th[k,m][9] for k in range(2)]),np.array([v.fb[k,m][9] for k in range(2)]),self.latest_records,complete_offer_journal=True,source_domain='live native received frontier')
        if c.missing_source:raise ValueError('unmatched live native ledger identity')
        return c,ReciprocalR99(c),req
    def current_forecast(self,mode,banks,cooperative_banks,*,authorized=False):
        if not authorized:raise PermissionError('fitting and adaptive inference disabled during assembly')
        c,r,req=self.current_connection();rows=[v for k,v in req.items() if k[0]==mode]
        if len(rows)!=54:raise ValueError('no eligible original reservation state')
        a=rows[0];return r.forward(mode,a.ordinal,a.state,banks,cooperative_banks,authorized=True)
    def bind_future_provider(self,provider,*,publication_sink=None,authorized=False):
        if not authorized:raise PermissionError('future inference provider disabled in assembly')
        if self.calls:raise ValueError('bind independent chronological provider before replay')
        if not callable(provider):raise TypeError('provider must be a callable returning independent banks and calibrated thresholds')
        if publication_sink is not None and not callable(publication_sink):raise TypeError('publication sink must be callable')
        self.provider=provider;self.publication_sink=publication_sink
    def consume_candidates(self,domains,*,authorized=False):
        """Original five native one-step competition consumers. Future
        independently trained bank/threshold domains must be supplied explicitly.
        Output remains shadow evidence, never a protected order override.
        """
        if not authorized:raise PermissionError('candidate execution disabled during assembly')
        c,r,req=self.current_connection();i=len(c.d)-1;row=self.source.rows[-1];now=int(row['dt']);t=int(row['t']);out={}
        for mode in (0,1):
            spec=domains[mode];banks=spec['banks'];coop=spec['cooperative_banks'];th=spec['thresholds'];trained=spec['thresholds_trained_before_ms']
            if spec['provenance']!='independent-native-forward-calibration' or trained>=now or set(th)!={x[0] for x in CONFIG}:raise ValueError('missing independent forward calibration')
            surfaces={}
            for v,(name,um,kind,correct) in enumerate(CONFIG):
                slots=self.candidate_slots[mode,v];st=self.state(slots,now)
                if st<0 or t-now>2000:out[mode,name]=-1;continue
                if st not in surfaces:
                    pub={o:c.adaptive_publication(mode,o,i,st,banks,authorized=True) for o in ORIGINS}
                    surfaces[st]=r.policy_variants(mode,i,st,pub,coop)
                scores=np.zeros((7,2),'f4');scores[st]=surfaces[st][kind]
                cutoff=np.ascontiguousarray(th[name],'f8');mask=np.ascontiguousarray(row['raw_mask'],'i4');parent=int(row['original_policy_out'].reshape(2,16)[mode,2] if correct else row['p'][mode])
                if cutoff.shape!=(2,) or not np.isfinite(cutoff).all():raise ValueError('invalid native policy threshold')
                # Same original V16 capacity/state/competition function. True
                # nine-source membership is used only by the new native bank.
                out[mode,name]=int(self.source.core.v16_step(slots.ctypes.data,now,t,parent,mask.ctypes.data,scores.ctypes.data,cutoff.ctypes.data,3,int(um==0),um))
        return MappingProxyType(out)
    def receipt(self):
        return dict(live_offer_callbacks=self.calls,live_eligible_query_deliveries=self._query_count,live_schedule_origins=len(self.delivered),live_matured_record_reads=self.ready_rows,live_last_matured_records=len(self.latest_records)-self._terminal_only,terminal_records_delivered=self._terminal_only,finalized_native_book_records=len(self.latest_records) if self._finalized else None,terminal_receiver_finalized=self._finalized,native_anchor_rows_consumed=self._snapshot_cursor,native_anchor_rows_read=self._native_rows_read,native_incremental_reader=self._matured_reader is not None,fit_called=False,residual_called=False,authority_changed=False)
