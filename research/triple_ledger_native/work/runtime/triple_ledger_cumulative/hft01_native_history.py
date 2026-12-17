"""Original HFT01 endpoint teaching and chronological recipient handoff.

The stored records are native endpoint descriptors, not a forecast bank. On
reload the same HFT01 scanner regenerates the exact observed arrays. Original
source reference population and native book priors remain distinct.
"""
import ast,json,hashlib
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import numpy as np
from hft01_endpoint_memory_connection import HFT1EndpointReceiver
from hft01_07_learner_connection import H1,DeferredCall
from h00_h01_january_connection import january_front
from native_prior_handoffs import CommittedHistory,digest
from hft01_original_fold import Q

def plain(x):
    if isinstance(x,np.generic):return x.item()
    if isinstance(x,np.ndarray):return x.tolist()
    raise TypeError(type(x).__name__)

class EndpointParent:
    """Only the fields HFT01 reads from its inherited native parent."""
    def __init__(self,q,month,records,lanes):
        self.q=q;self.month=int(month);self.records=records;self.lane_map=lanes
    def packet(self,j):
        a=self.records[j];b,s=a['book'],a['side'];f=a['fill'];r=a['request'];end=a['end'];ready=a['ready'];cmp=a['comparator']
        if not 0<=f<end<=len(self.q) or not f<=ready<len(self.q) or not end<=ready+1:raise ValueError('HFT01 native endpoint')
        return dict(meta={k:a[k] for k in ('identity','fill','book','side','ready','exit','cash')},book=b,side=s,ready=ready,end=end,valid=a['valid'],comparator=cmp,signed={'r':np.array([r],'i4')})

def pack_parent(receiver):
    # Capture precisely the same inherited path descriptor used by HFT01,
    # including an absent comparator; do not invent an exit request.
    records=[];keys={};lanes=[]
    for k,l in receiver.lanes.items():
        ids=[]
        for v in l['paths']:
            p=v['p'];m=p['meta'];key=tuple(m['identity']);r={x:m[x] for x in ('identity','fill','book','side','ready','exit','cash')}
            r.update(request=int(p['signed']['r'][0]),comparator=int(p['comparator']),end=int(p['end']),valid=bool(p['valid']))
            r=json.loads(json.dumps(r,default=plain))
            if key in keys:
                j=keys[key]
                if records[j]!=r:raise ValueError('HFT01 conflicting native identity')
            else:j=len(records);keys[key]=j;records.append(r)
            ids.append(j)
        lanes.append(dict(key=repr(k),teacher=list(l['teacher']),paths=ids))
    return EndpointParent(receiver.q,receiver.parent.month,records,lanes)

def january_receiver(q,lanes,cutoff):
    p=january_front(q,lanes,cutoff);records=[]
    for m in p.records:
        b=m['book'];f=m['fill'];e=m['exit'];r=m['ready'];valid=f+1<e<r and q['t'][e]-q['t'][f]<=30000 and not np.any(np.diff(q['t'][f:e+1])>2000)
        end=e+1 if valid and b==0 else r+1 if valid else f+1
        # January R5 book evidence has a real settlement but no independently
        # authenticated request offset. Preserve that unknown, not e-f-1 as
        # an Actual request. Virtual comparator is the original extrema offset.
        comparator=e-f-1 if valid and b!=0 else -1
        records.append(dict(m,request=-1,comparator=comparator,end=end,valid=bool(valid)))
    r=HFT1EndpointReceiver(EndpointParent(p.q,1,records,p.lane_map));proof=r.connect()
    return r,proof

def publish(receiver,path,complete,source_tape):
    p=pack_parent(receiver);q=p.q;source=Path(source_tape)
    if complete and len(q) not in (source.stat().st_size//16,source.stat().st_size//16-1):raise ValueError('HFT01 diagnostic cannot publish full month')
    meta=dict(month=p.month,quote_count=len(q),quote_prefix_sha256=hashlib.sha256(memoryview(q)).hexdigest(),tape_sha256=digest(source),complete_month=bool(complete),records=p.records,lanes=p.lane_map,fit_called=False,authority_changed=False)
    np.savez_compressed(path,meta=np.asarray(json.dumps(meta,default=plain)))
    return dict(complete_month=bool(complete),history_sha256=digest(path),native_paths=len(p.records),recipient_origins=len(p.lane_map),recipient_lanes=len({ast.literal_eval(v['key'])[0] for v in p.lane_map}),fit_called=False,authority_changed=False)

def reopen(path,tape,expected,*,require_complete=True):
    if digest(path)!=expected:raise ValueError('HFT01 native history checksum')
    with np.load(path,allow_pickle=False) as z:m=json.loads(str(z['meta']))
    if (require_complete and not m['complete_month']) or m['fit_called'] or m['authority_changed'] or digest(tape)!=m['tape_sha256']:raise ValueError('HFT01 native history provenance')
    q=np.memmap(tape,Q,'r')[:m['quote_count']]
    if hashlib.sha256(memoryview(q)).hexdigest()!=m['quote_prefix_sha256']:raise ValueError('HFT01 native quote prefix')
    r=HFT1EndpointReceiver(EndpointParent(q,m['month'],m['records'],m['lanes']));return r

class HFT01Prior:
    def __init__(self,output,raw,month,cutoff):
        self.month=int(month);self.cutoff=int(cutoff)
        self.ref=CommittedHistory.find(output,raw,month-1,'hft01_native_history','hft01_native',cutoff) if month>1 else None
        self._receiver=None
    def history(self):
        if self.ref is None:raise FileNotFoundError('complete preceding HFT01 native month missing')
        if self._receiver is None:
            self._receiver=reopen(self.ref.path,self.ref.tape,self.ref.sha256);self._receiver.connect()
        return self._receiver
    def fit_arguments(self,key):
        # Original preceding-month date split, applied to the independent
        # recipient's observed paths. Never use the next month's outcomes.
        r=self.history();lane=r.lanes[key];ps=lane['paths'];q=r.q
        days=np.unique(q['t'][np.array([p['p']['meta']['fill'] for p in ps],'i4')]//86400000)
        if not len(days):return {}
        cut=int(days[int(len(days)*.7)]*86400000)
        # HFT01 fit's original trainrows performs the 32s embargo itself.
        return r.fit_arguments(key,cut)
    def attach(self,receiver):
        receiver.native_prior=self
        return dict(prior_month=self.month-1,available=self.ref is not None,complete_prior_required=True,fit_called=False,authority_changed=False)
