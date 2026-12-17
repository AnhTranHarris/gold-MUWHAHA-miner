"""Original H06R 4S two-specialist transfer, consuming native 4R events.
No separate learner exists in original 4S; never fit or alter 4R banks/gates.
The original 4S requests remain advisory and hypothetical economics remain
separate from observed signed book cash. No authority changes.
"""
from collections import Counter
from types import MappingProxyType
import numpy as np
from h06r4s_pretraining import combine
from h06r4c_pretraining import H,ro
from h06r4r_pretraining import LAT


def selected_requests(result,trace_available,boundary=-1):
    """Original 4S formula: ledger_race profit and trace_race loss.
    -1 is the live no-request sentinel, not a future settlement/order.
    Missing trace coverage remains unknown, not silently treated as a loss veto.
    """
    if result is None:
        # Explicit original January frozen-reference cold start only. Native
        # absent states must stay None and never call this fallback.
        a=boundary;b=boundary if trace_available else None
    else:
        modes=result['modes'];assert 'ledger_race' in modes
        a=int(modes['ledger_race']['requests']['profit'][0]);b=int(modes['trace_race']['requests']['loss'][0]) if trace_available else None
    c=int(combine(boundary,a,b)) if b is not None else None
    return MappingProxyType(dict(reference=boundary,ledger_race_profit=a,trace_race_loss=b,cooperation=c))

class TransferEventConsumer:
    def __init__(self,source,journal):
        self.source=source;self.journal=journal;self.counts=Counter();self.native_reads=0;self.last={};self.source_events=0
        self.journal.execute('CREATE TABLE transfer4s(trade INTEGER,side INTEGER,event INTEGER,fill INTEGER,profit INTEGER,loss INTEGER,coop INTEGER,PRIMARY KEY(trade,side,event)) WITHOUT ROWID')
    def receive(self,packet):
        key=packet['recipient'];origin=packet['origin'];teacher=packet['teacher'];trade=packet['trade'];fill=packet['fill'];event=packet['event']
        assert teacher==(key[:2] if origin=='own' else key[2:]) and packet['received_frontier']==event+1 and not packet['authority_changed']
        ref=packet['reference'];side=teacher[1]
        trace_available=(self.source.race.trace.at(fill,side,event+1) is not None) if ref is None else 'trace_race' in ref['modes']
        if ref is None:assert self.source.month==1
        requests=selected_requests(ref,trace_available)
        native=packet['native'];native_requests=None if native is None else selected_requests(native,'trace_race' in native['modes'])
        # Every book and recipient keeps its own native bank output. Only the
        # identical immutable historical reference can share a journal row.
        row=(trade,side,event,fill,requests['ledger_race_profit'],requests['trace_race_loss'],requests['cooperation'])
        existing=self.journal.execute('SELECT trade,side,event,fill,profit,loss,coop FROM transfer4s WHERE trade=? AND side=? AND event=?',(trade,side,event)).fetchone()
        if existing is None:
            self.journal.execute('INSERT INTO transfer4s VALUES(?,?,?,?,?,?,?)',row);self.source_events+=1
        else:assert existing==row
        out=MappingProxyType(dict(recipient=key,origin=origin,teacher=teacher,trade=trade,fill=fill,event=event,received_frontier=event+1,trace_available=trace_available,reference_requests=requests,native_requests=native_requests,authority_changed=False))
        self.last[(key,origin)]=out;self.counts[(key,origin)]+=1;self.native_reads+=int(native_requests is not None)
        return out
    def connect_matured(self,receiver):
        """Use the recorded event-time requests in the original matured grader.
        Execute the original latency grade on each recorded event-derived
        request, preserving the independent virtual extremum baseline. Compare
        the result with the preceding source-native adapter before replacing
        both the request and grade input to every recipient.
        """
        self.journal.commit();rebuilt={};checked=0;cooperation=Counter()
        for ident,p in receiver.cache.items():
            original=receiver.receiver.cache[ident];v=original['race'];trade=int(v['evidence'][0]);f=int(v['evidence'][1]);r=int(v['boundary']-f);side=p['side'];event=int(original['event'][-1])
            row=self.journal.execute('SELECT fill,profit,loss,coop FROM transfer4s WHERE trade=? AND side=? AND event=?',(trade,side,event)).fetchone()
            if row is None:raise AssertionError(('4S missing event consumer request',ident,event))
            assert row[0]==f and f<event<p['ready']
            def mature(x):return r if x==-1 else x
            req=MappingProxyType(dict(reference=r,ledger_race_profit=mature(row[1]),trace_race_loss=mature(row[2]),cooperation=mature(row[3])))
            assert dict(req)==dict(p['requests']),(ident,dict(req),dict(p['requests']))
            # Exact original H06R execution grader; virtual extrema remain
            # observed unit-cash comparators, never manufactured order requests.
            q=self.source.q[:receiver.cutoff];gap=self.source.gap[:receiver.cutoff];hyp={}
            for name,off in req.items():
                before=p['hypothetical'][name]
                if off is None:
                    assert before is None;hyp[name]=None;continue
                if off==r and p['book']!=0:
                    cash=original['baseline_signed_cash'];known=np.ones(3,bool)
                else:
                    if off!=r:assert off in original['event']-f and 0<off<r
                    grades=[H['grade'](q,gap,np.array([f],'i4'),np.array([side],'i1'),np.array([off],'i4'),lat) for lat in LAT]
                    cash=np.array([a[0][0] for a in grades],'i8');known=np.array([a[1][0] for a in grades],bool)
                objective=(-1 if p['book']==2 else 1)*cash
                assert before is not None
                for nm,a in [('signed_cash',cash),('known',known),('objective',objective)]:np.testing.assert_array_equal(a,before[nm])
                hyp[name]=MappingProxyType(dict(signed_cash=ro(cash),known=ro(known),objective=ro(objective),reference_only=True))
                checked+=1
                if off!=r:cooperation[name]+=1
            rebuilt[ident]=MappingProxyType(dict(p,requests=req,hypothetical=MappingProxyType(hyp),request_provenance='native_4R_event_to_4S_transfer'))
        def get(p):
            if p is None:return None
            # Each fill/side/book maps to exactly one admitted trade. The 4R
            # receiver carries the actual native identity, not source aliases.
            return by_object[id(p)]
        by_object={id(old):rebuilt[k] for k,old in receiver.cache.items()}
        for key,rows in receiver.histories.items():receiver.histories[key]=[(i,get(a),get(b),ready) for i,a,b,ready in rows]
        receiver.cache=rebuilt
        return dict(status='PASS_EVENT_TRANSFER_TO_MATURED_GRADER',native_event_source_rows=self.source_events,recipient_lanes=len({k for k,o in self.counts}),recipient_origins=len(self.counts),recipient_deliveries=sum(self.counts.values()),matured_paths=len(rebuilt),verified_request_grade_links=checked,observed_reference_interventions=dict(cooperation),native_bank_reads=self.native_reads,missing_required_events=0,fit_called=False,authority_changed=False)
