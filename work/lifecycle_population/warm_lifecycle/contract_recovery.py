"""Rebind exact base H06R4U frozen inference. Extended ledger/memory callbacks
are not implied by this independent base-observer qualification."""
import hashlib,struct
import numpy as np
def digest(a):
 h=hashlib.sha256()
 for k in ('x','o','bar'):
  v=np.ascontiguousarray(a[k]);h.update(k.encode()+v.dtype.str.encode());h.update(np.asarray(v.shape,'<i8').tobytes());h.update(v.tobytes())
 for k in sorted(a['forecasts']):
  v=np.ascontiguousarray(a['forecasts'][k]);h.update(k.encode()+v.dtype.str.encode());h.update(v.tobytes());h.update(struct.pack('<i',a['choices'][k]))
 return h.hexdigest()
def parent_state(u,base,start):
 # Original source/native bank separation: these engineering fixtures have
 # no bound fitted 4U native heads; never silently drop an attached bank.
 if u.native_banks:raise RuntimeError('WU35 native 4U bank requires independent asset binding')
 return dict(month=u.source.month,frontier=start,pending=[dict(trade=int(t),side=int(s),fill=int(a['fill']),event=int(a['event'])) for (t,s),a in u.obs.items() if (t,s) not in u.res and int(a['fill'])>=base],
             observations=[dict(trade=int(t),side=int(s),fill=int(a['fill']),event=int(a['event']),sha256=digest(a)) for (t,s),a in u.obs.items()])
def fresh_consumer(q,month,base,start,pending):
 from h06r4u_event_connection import ContractEventConsumer
 from h06r4u_pretraining import ContractSource
 from received_quote_input import ReceivedQuoteInput
 from collections import Counter
 q.flags.writeable=False
 u=ContractEventConsumer.__new__(ContractEventConsumer)
 u.source=ContractSource(ReceivedQuoteInput(q,month),month);u.q=u.source.q;u.gap=u.source.gap;u.cutoff=len(q)
 u.obs={(p['trade'],p['side']):dict(fill=p['fill']-base,event=p['event']-base) for p in pending}
 u.res={};u.routes={};u.native_banks={};u.native_bank_reads=0;u.error=None;u.last=start-base-1;u.lanes=Counter();u.requests_checked=0
 return u
