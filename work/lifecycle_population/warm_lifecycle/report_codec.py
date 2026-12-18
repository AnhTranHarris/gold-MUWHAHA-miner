"""Bounded store-local, exact bytes-only report codec. Never a prediction cache."""
from collections import Counter,OrderedDict
import zlib
STATS=Counter()
class BytesLRU:
    def __init__(self,name,limit=1<<20,entries=2048):
        self.name=name;self.limit=limit;self.entries=entries;self.data=OrderedDict();self.nbytes=0
    def get(self,key,fn):
        # Hash table checks exact byte equality; no collision-based shortcut.
        if type(key) is not bytes or len(key)>16384:
            STATS[self.name+'_bypass']+=1;return fn(key)
        d=self.data
        if key in d:
            d.move_to_end(key);STATS[self.name+'_hits']+=1;return d[key][0]
        STATS[self.name+'_misses']+=1;y=fn(key)
        # Include conservative per-entry Python accounting allowance.
        n=len(key)+len(y)+256
        if n>self.limit:return y
        while d and (len(d)>=self.entries or self.nbytes+n>self.limit):
            _,(_,old)=d.popitem(last=False);self.nbytes-=old;STATS[self.name+'_evictions']+=1
        d[key]=(y,n);self.nbytes+=n
        STATS[self.name+'_peak_accounted_bytes']=max(STATS[self.name+'_peak_accounted_bytes'],self.nbytes)
        STATS[self.name+'_peak_entries']=max(STATS[self.name+'_peak_entries'],len(d))
        return y
    def clear(self):
        self.data.clear();self.nbytes=0
class Codec:
    def __init__(self):
        self.write=BytesLRU('compress');self.read=BytesLRU('decompress')
    def compress(self,raw,level=1):
        if level!=1:return zlib.compress(raw,level)
        return self.write.get(raw,_zip)
    def decompress(self,z):
        return self.read.get(z,zlib.decompress)
    def clear(self):
        self.write.clear();self.read.clear()
def _zip(raw):return zlib.compress(raw,1)
