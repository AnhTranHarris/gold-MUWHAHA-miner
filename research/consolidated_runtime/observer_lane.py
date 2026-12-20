"""Bounded causal handoff to an independent research observer process.

The parent is the only order-authoritative owner. The worker receives one
completed chronological quote block and immutable already-published source
packets; it runs the *original* H06 observer graph, with its own ledger state.
The producer never consumes its predictions or waits for future information.
"""
import ctypes as C
import multiprocessing as mp
import time,traceback
from collections.abc import Mapping
from collections import deque
import numpy as np
P=C.c_void_p;I=C.c_int
OFFER=C.CFUNCTYPE(I,I)

def packet(x):
    if isinstance(x,Mapping):return {k:packet(v) for k,v in x.items()}
    if isinstance(x,np.ndarray):return x.copy()
    if isinstance(x,tuple):return tuple(packet(v) for v in x)
    if isinstance(x,list):return [packet(v) for v in x]
    return x

def sig(lib,name,types):
    f=getattr(lib,name);f.argtypes=types;f.restype=I;return f

def run_observer(conn,lib,h,q,raw,received,pipeline,n):
    start=time.monotonic()
    r99=received.r99;v12=received.r61.v12
    # No research database or current position is shared with execution.
    r99.guard_spool=None
    expiry=deque();pending={}
    next_j=1
    try:
        @OFFER
        def publish(j):
            try:
                item=pending.pop(j)
                now=int(raw[j-1]['t'])
                while r99.rows and next(iter(r99.rows.values()))[0]<now-120000:r99.rows.popitem(last=False)
                while expiry and expiry[0][0]<now-120000:
                    _,d=expiry.popleft();v12.rows.pop(d,None)
                z,vs=item
                if z is not None:r99.rows[j]=z
                if vs is not None:
                    v12.rows[j-1]=vs;expiry.append((now,j-1))
                return 1
            except Exception:
                traceback.print_exc();return 0
        step=sig(lib,'tl_observer_receive',[P,P,I,P,I,OFFER])
        while True:
            data=conn.recv()
            if data[0]=='finish':
                if next_j!=n or pending:raise RuntimeError('observer frontier incomplete')
                proof=pipeline.receipt()
                from warm_lifecycle.observer_forecasts import STATS as forecasts
                from warm_lifecycle.wu44_observer_event import STATS as events
                from warm_lifecycle.wu40_resolution_batch import STATS as resolution
                conn.send(('done',proof,dict(forecasts),dict(events),dict(resolution),time.monotonic()-start))
                return
            _,j,end,frames,offers=data
            if j!=next_j or len(frames)!=end-j or pending:raise RuntimeError('nonsequential observer packet')
            q[j:end]=raw[j:end]
            pending.update(offers)
            ordinals=np.asarray(list(offers),'i4')
            if len(ordinals) and (ordinals[0]<j or ordinals[-1]>=end or np.any(ordinals[1:]<=ordinals[:-1])):raise RuntimeError('offer outside received block')
            if not step(h,frames.ctypes.data,len(frames),ordinals.ctypes.data,len(ordinals),publish):
                raise RuntimeError(('observer rejected source',j,end,pipeline.b.error,pipeline.u.error,pipeline.r.error,pipeline.t.error,pipeline.n.error,pipeline.e.error))
            if pending:raise RuntimeError('observer lost offers')
            next_j=end
            conn.send(('frontier',end))
    except BaseException:
        try:conn.send(('error',traceback.format_exc()))
        except Exception:pass
        raise
    finally:conn.close()

class ObserverLane:
    def __init__(self,lib,h,q,raw,received,pipeline,n):
        self.lib=lib;self.h=h;self.received=received;self.pending={};self.n=n
        self.frontier=1;self.sent=1;self.blocks=0;self.offers=0;self.max_block=0;self.wait=0.
        # Fork occurs before quote 1. Existing native observer bindings and
        # immutable frozen specialist banks become private worker state.
        ctx=mp.get_context('fork');self.conn,worker=ctx.Pipe()
        self.process=ctx.Process(target=run_observer,args=(worker,lib,h,q,raw,received,pipeline,n),name='triple-ledger-observer')
        self.process.start();worker.close()
        if not sig(lib,'tl_separate_producer',[P])(h):self.abort();raise RuntimeError('producer bind')
        self.take=sig(lib,'tl_take_execution_facts',[P,I,P])
    def offer(self,d):
        f=d+1
        if f in self.pending:raise RuntimeError('duplicate upstream receipt')
        self.pending[f]=(packet(self.received.r99.rows.get(f)),packet(self.received.r61.v12.rows.get(d)))
    def acknowledge(self):
        start=time.monotonic()
        while not self.conn.poll(.25):
            if not self.process.is_alive():raise RuntimeError('independent observer died')
        msg=self.conn.recv();self.wait+=time.monotonic()-start
        if msg[0]=='error':raise RuntimeError(msg[1])
        return msg
    def advance(self,j,end):
        if j!=self.sent:raise RuntimeError('producer frontier mismatch')
        # Exactly one block may be in flight: bounded memory/backpressure.
        if self.frontier<self.sent:
            ack=self.acknowledge()
            if ack!=('frontier',self.sent):raise RuntimeError(('observer acknowledgement',ack))
            self.frontier=self.sent
        facts=np.empty((end-j,15),'i8')
        if not self.take(self.h,len(facts),facts.ctypes.data):raise RuntimeError('native fact receipt')
        offers=self.pending;self.pending={}
        self.conn.send(('block',j,end,facts,offers))
        self.sent=end;self.blocks+=1;self.offers+=len(offers);self.max_block=max(self.max_block,len(facts))
    def finish(self):
        if self.frontier<self.sent:
            if self.acknowledge()!=('frontier',self.sent):raise RuntimeError('final observer frontier')
            self.frontier=self.sent
        if self.frontier!=self.n:raise RuntimeError('incomplete population')
        self.conn.send(('finish',))
        msg=self.acknowledge()
        if msg[0]!='done':raise RuntimeError(msg)
        self.process.join(10)
        if self.process.exitcode!=0:raise RuntimeError('observer exit')
        _,proof,forecasts,events,resolution,span=msg
        # R99 publishing/guard spool is owned by execution; only read counts
        # and R61 actual-fill projections are owned by the observer lane.
        child=proof['received_trace'];parent=self.received.receipt()
        parent['r99']['packet_reads']=child['r99'].get('packet_reads',0)+parent['r99'].get('packet_reads',0)
        parent['r61']=child['r61'];proof['received_trace']=parent
        from warm_lifecycle.observer_forecasts import STATS as F
        from warm_lifecycle.wu44_observer_event import STATS as E
        from warm_lifecycle.wu40_resolution_batch import STATS as R
        F.update(forecasts);E.update(events);R.update(resolution)
        self.conn.close()
        self.metrics=dict(quote_frontier=self.frontier,blocks=self.blocks,offers=self.offers,maximum_fact_block=self.max_block,maximum_inflight_blocks=1,observer_wall_seconds=span,parent_wait_seconds=self.wait)
        return proof
    def abort(self):
        if self.process.is_alive():self.process.terminate()
        self.process.join(5)
        self.conn.close()
