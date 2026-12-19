"""Research-only exact compressed bytes reuse, bounded across eight commits.
No report records, keys, persistence, compression level or trading inputs change.
"""
from collections import Counter,OrderedDict
import zlib
STATS=Counter()
class Cache:
    def __init__(self,verify=False,limit=8<<20,entries=8192,interval=8,max_payload=65536):
        self.verify=verify;self.limit=limit;self.entries=entries;self.interval=interval;self.max_payload=max_payload
        self.data=OrderedDict();self.nbytes=0;self.frontiers=0
    def compress(self,raw,level=1):
        if level!=1 or type(raw) is not bytes or len(raw)>self.max_payload:
            STATS['bypass']+=1;return zlib.compress(raw,level)
        val=self.data.get(raw)
        if val is not None:
            self.data.move_to_end(raw)
            STATS['hits']+=1;STATS['input_bytes_avoided']+=len(raw)
            if self.verify:
                assert val[0]==zlib.compress(raw,level)
                STATS['verified_hits']+=1
            return val[0]
        z=zlib.compress(raw,level);STATS['misses']+=1
        n=len(raw)+len(z)+320
        if n>self.limit:return z
        while self.data and (len(self.data)>=self.entries or self.nbytes+n>self.limit):
            _,(_,cost)=self.data.popitem(last=False);self.nbytes-=cost
            STATS['evictions']+=1
        self.data[raw]=(z,n);self.nbytes+=n
        STATS['peak_accounted_bytes']=max(STATS['peak_accounted_bytes'],self.nbytes)
        STATS['peak_entries']=max(STATS['peak_entries'],len(self.data))
        return z
    def clear(self):
        self.data.clear();self.nbytes=0
    def advance(self):
        self.frontiers+=1
        if self.frontiers%self.interval==0:
            self.clear();STATS['frontier_expirations']+=1

def install(verify=False,tiny=False):
    from .report_spool import EvidenceStore
    init,commit,finish,close=EvidenceStore.__init__,EvidenceStore.commit,EvidenceStore.finish,EvidenceStore.close
    def start(self,*args,**kw):
        init(self,*args,**kw)
        if kw.get('create',True):
            assert self.codec is None
            self._wu21_cache=Cache(verify,limit=1<<20,entries=2048,max_payload=128) if tiny else Cache(verify)
            self.compress=self._wu21_cache.compress
    def after(self,*args,**kw):
        out=commit(self,*args,**kw)
        if hasattr(self,'_wu21_cache'):self._wu21_cache.advance()
        return out
    def end(self,*args,**kw):
        out=finish(self,*args,**kw)
        if hasattr(self,'_wu21_cache'):self._wu21_cache.clear()
        return out
    def done(self,*args,**kw):
        try:return close(self,*args,**kw)
        finally:
            if hasattr(self,'_wu21_cache'):self._wu21_cache.clear()
    EvidenceStore.__init__,EvidenceStore.commit,EvidenceStore.finish,EvidenceStore.close=start,after,end,done
