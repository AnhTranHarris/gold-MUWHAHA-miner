"""Whole-report transaction transport. Never enters a trade/learner callback.

The in-flight frontier stores canonical typed bytes, then one native bulk zstd
call compresses the immutable values before the original durable SQL commit.
The negative-key index is conservative: a possible hit MUST query the unique
SQL index. No authoritative state, report row, ordering or maturity is lost.
"""
from collections import Counter

class FrontierCodec:
    def __init__(self, compressor, *, bits=23, threads=2):
        self.compressor=compressor
        self.threads=threads
        self.mask=(1<<bits)-1
        self.bits=bits
        self.index=bytearray(1<<(bits-3))
        self.stats=Counter()
    def _positions(self,ident):
        # Hash equality isn't evidence identity. Both hits are only a hint.
        h=hash(ident)&((1<<64)-1)
        return h&self.mask,(h>>self.bits)&self.mask
    def add(self, ident):
        a,b=self._positions(ident);m=self.index
        m[a>>3]|=1<<(a&7);m[b>>3]|=1<<(b&7)
    def maybe(self,ident):
        a,b=self._positions(ident);m=self.index
        return bool(m[a>>3]&(1<<(a&7)) and m[b>>3]&(1<<(b&7)))
    def compress_rows(self, pending):
        # Preserve exact insertion order of mixed binary references & payloads.
        raw=[v[1:] for v in pending.values() if v.startswith(b'U')]
        self.stats['records']+=len(pending)
        self.stats['payloads']+=len(raw)
        self.stats['raw_bytes']+=sum(map(len,raw))
        if len(raw)>=64:
            result=self.compressor.multi_compress_to_buffer(raw,threads=self.threads)
            encoded=iter(b'Z'+x.tobytes() for x in result)
            self.stats['native_batches']+=1
        else:
            encoded=iter(b'Z'+self.compressor.compress(x) for x in raw)
        return ((g,k,next(encoded) if v.startswith(b'U') else v) for (g,k),v in pending.items())
