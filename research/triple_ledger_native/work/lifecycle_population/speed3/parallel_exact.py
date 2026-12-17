"""Optional independent ledger/direction adviser concurrency.

Only the R99 per-book, per-direction fit computations are parallelized.
The received connection, maturity cutoffs, native slot clock and all
publications are ordered on the main thread; futures join before publication.
"""
import inspect,textwrap,os,threading
from concurrent.futures import ThreadPoolExecutor
from prior_cache import PriorCache
import numpy as np

def install():
    from restore_entry import RestoredEntryBank
    workers=max(1,min(6,int(os.getenv('TL_SPECIALIST_WORKERS','3'))))
    threshold=max(0,int(os.getenv('TL_PARALLEL_MIN_OFFERS','256')))
    def all_heads(self,c,t):
        groups=[(b,s) for b in (0,1,2) for s in (0,1)]
        def compute(pair):
            b,s=pair;origin=((b,s,-1,0),'own')
            roles=('economic','orientation','direct') if b!=0 else ('economic','direct')
            return [(b,s,role,self._predict(c,origin,role,None if role=='direct' else 6,t)) for role in roles]
        if workers==1 or len(c.d)<threshold:return [z for pair in groups for z in compute(pair)]
        # Prime all per-cutoff lane/counter calculations serially. The native
        # closed-branch cache and Python connection dicts are not thread-safe
        # for mutation, and workers only read these already materialized lanes.
        for b,s in groups:
            origin=((b,s,-1,0),'own');c.source_book(1,b,t);c.lane(1,origin,t)
        if not hasattr(self,'_tl_pool'):
            if not hasattr(self,'_tl_prior_cache'):self._tl_prior_cache=PriorCache()
            self._tl_stats_lock=threading.Lock()
            self._tl_pool=ThreadPoolExecutor(max_workers=workers,thread_name_prefix='tl-ledger')
        # map yields in input order and materialization joins all futures.
        return [z for result in self._tl_pool.map(compute,groups) for z in result]
    old=RestoredEntryBank.receive;s=textwrap.dedent(inspect.getsource(old))
    begin=s.index('        pred={}');end=s.index('        original=None',begin)
    s=s[:begin]+'''        pred={}
        for b,s,role,v in tl_all_heads(self,c,t):
            if role!='direct':
                pred[b,s,role]=v
                if v is not None:
                    col=0 if role=='economic' else 2
                    vals[b,s,col:col+len(v)]=np.clip(v,0,1) if role=='orientation' else v
                    valid[b,s,col:col+len(v)]=1
            elif v is not None:
                vals[b,s,3:31]=v.ravel();valid[b,s,3:31]=1
'''+s[end:]
    s=s.replace('super()', 'super(RestoredEntryBank,self)')
    scope=dict(old.__globals__,tl_all_heads=all_heads,RestoredEntryBank=RestoredEntryBank)
    exec(compile(s,'<ordered parallel R99 advisers>','exec'),scope)
    RestoredEntryBank.receive=scope['receive']
    print(f'Independent ledger/direction adviser concurrency: {workers} workers, min offer frontier {threshold}',flush=True)
