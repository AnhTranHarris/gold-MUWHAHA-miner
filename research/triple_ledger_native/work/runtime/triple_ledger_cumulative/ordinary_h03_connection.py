"""Ordinary H03 reference and learning recipient connection. No training.
The native packet is the independent book outcome; H03 source targets remain
original timer/H01-relative reference labels, not actual account settlements.
"""
from dataclasses import dataclass
from collections import defaultdict,Counter
import numpy as np
from h03_pretraining import H03Source,FAMILIES,Record,LANES,SCHEDULES,ro,W
from v12_book_inputs import api,ptr,P,I,L

@dataclass(frozen=True)
class H03Delivery:
    key:tuple
    native_lane:int
    identity:np.ndarray
    own:np.ndarray
    peer:object
    reference:Record
    ready:int

class H03NativeRecipients:
    def __init__(self,lib,h,book,cutoff,witness_limit=None,delivery_sink=None):
        if cutoff<=0:raise ValueError('invalid cutoff')
        self.cutoff=cutoff;self.witness_limit=witness_limit;self.delivery_sink=delivery_sink
        self.histories={key:[] for key in LANES};self.counts={key:Counter() for key in LANES};self.byfill=defaultdict(list)
        self.source_history=[];self.source_count=Counter();self.source_sink=None
        count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);m=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4')
        for key in LANES:
            for i in range(count(h,*key)):
                if not lane(h,*key,i,cutoff,ptr(m),ptr(hist),ptr(path),ptr(r1)):continue
                packet=book.read(*key,i,cutoff)
                if packet is None:continue
                own,peer=packet;own=getattr(own,'evidence',own);peer=getattr(peer,'evidence',peer) if peer is not None else None
                assert tuple(own[4:6])==key[:2] and own[0]==m[0] and own[1]==m[1]
                if key[2]>=0:assert peer is not None and tuple(peer[4:6])==key[2:] and peer[0]==m[0] and peer[1]==m[1]
                ready=max(int(m[5]),int(m[10]),int(own[8]),int(own[10]),int(peer[8]) if peer is not None else -1,int(peer[10]) if peer is not None else -1)
                if ready>=cutoff:raise ValueError('native book maturity')
                self.byfill[int(m[1])].append((key,i,ro(m),ro(own),ro(peer) if peer is not None else None,ready))
    def receive(self,r):
        if r.ready>=self.cutoff:raise ValueError('premature H03 source')
        # Keep source-only references separate, including the hindsight-selected
        # source population. They are available to all six recipient identities
        # with their actual source readiness, never relabeled as actual outcomes.
        if r.origin=='source':
            self.source_count[r.family]+=1
            if self.source_sink:self.source_sink(r)
            else:self.source_history.append(r)
            return
        for key,i,m,own,peer,ready in self.byfill.get(r.fill,()):
            if self.witness_limit is not None and self.counts[key][r.family]>=self.witness_limit:continue
            row=H03Delivery(key,i,m,own,peer,r,max(ready,r.ready))
            assert row.ready<self.cutoff
            self.counts[key][r.family]+=1
            if self.delivery_sink:self.delivery_sink(row)
            else:self.histories[key].append(row)
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid H03 recipient/frontier')
        return tuple(r for r in self.histories[key] if r.ready<cutoff)
    def source_read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid H03 source/frontier')
        return tuple(r for r in self.source_history if r.ready<cutoff)
    def receipt(self):
        return dict(lanes={str(k):dict(v) for k,v in self.counts.items()},deliveries=sum(sum(v.values()) for v in self.counts.values()),shared_source_counts=dict(self.source_count),shared_source_recipient_lanes=30 if self.source_count else 0,fit_called=False,authority_changed=False)

def refine_job_inputs(source,rows,decision_month):
    """Original six side/state x seven target ridge call arguments, not a fit.
    Source rows must be exact earlier-month, original training-partition rows.
    Unavailable target sentinels retain original eligibility/fallback.
    """
    if decision_month!=source.month+1 or decision_month>9:raise ValueError('invalid original refine fold')
    tr,_,split=source.refine_partitions(decision_month);eligible=frozenset(map(int,tr));rows=tuple(rows)
    for r in rows:
        if r.family!='refine_target' or r.origin!='R99 broad' or r.month!=source.month or int(r.extra[0]) not in eligible or int(r.extra[1])!=split:raise ValueError('wrong original refine fit population')
    x=np.array([r.features for r in rows],dtype='f4').reshape(-1,44);y=np.array([r.labels for r in rows],dtype='f4').reshape(-1,7);g=np.array([r.identity[6] for r in rows],'i1');k=np.array([r.identity[7] for r in rows],'i1')
    for group in range(6):
        for j in range(7):
            sel=(g==group)&(y[:,j]>-99998)&(k==(j>=5));n=int(sel.sum());xx=x[sel].astype('f8');yy=y[sel,j].astype('f8')
            if j in (0,1,5,6):yy=np.clip(yy,-10,10)
            reg=np.eye(44)*max(12,n*.0005);reg[0,0]=.01
            yield dict(group=group,target=j,side=group//3,state=group%3,rows=n,enabled=n>=200,xx=ro(xx),yy=ro(yy),reg=ro(reg),fit_end_ms=split-30000)

def connect_h03_native(lib,h,book,raw,month,cutoff,witness_limit=None,delivery_sink=None,source_sink=None,verify_refine=False):
    source=H03Source(raw,month);receiver=H03NativeRecipients(lib,h,book,cutoff,witness_limit,delivery_sink);receiver.source_sink=source_sink
    anchors=set(receiver.byfill);stats=[]
    # Full original schedules remain intact; only native-match materialization
    # is filtered. Source-transfer labels are retained separately as shared
    # causal references (external spool sink supported for large populations).
    for origin in SCHEDULES:stats.append(source.competing(origin,cutoff,receiver.receive,anchors))
    stats.append(source.competing('source',cutoff,receiver.receive))
    stats.append(source.refine_forecasts(cutoff,receiver.receive,anchors))
    stats.append(source.refine_targets(cutoff,receiver.receive,anchors,verify_original=verify_refine))
    stats.append(source.forensic('R99 broad',cutoff,receiver.receive,anchors))
    stats.append(source.forensic('source',cutoff,receiver.receive))
    result=receiver.receipt();result['source_scenarios']=stats
    return source,receiver,result
