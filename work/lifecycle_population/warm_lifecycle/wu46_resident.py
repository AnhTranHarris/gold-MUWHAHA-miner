"""Whole-route resident callback transport + ordered lossless report packet writer.
No trading authority, model weights, forecast calculations, ledger state or
received/maturity clock is changed. All database frontiers commit before retire.
"""
import ctypes as C
import os, time
from collections import Counter, OrderedDict
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import zstandard as zstd
from . import report_spool as spool
STATS=Counter()
@dataclass(frozen=True)
class Raw:
    data:bytes
    def __len__(self):return len(self.data)
@lru_cache(maxsize=4)
def _pair(path):
    lib=C.PyDLL(path)
    fn=lib.hg_forward_protected_pair
    fn.argtypes=[C.c_void_p,C.c_void_p,C.c_int];fn.restype=C.c_int
    return fn
def pair(engine,corrective,actual,end):
    # Same native function and chronological dependencies. Only this
    # serial entry point retains the calling thread's Python thread state.
    t=time.perf_counter()
    try:return _pair(str(engine))(corrective,actual,end)
    finally:
        STATS['resident_blocks']+=1
        STATS['resident_seconds']+=time.perf_counter()-t

def install():
    store=spool.EvidenceStore;dm=spool.DiskMap
    old_init,old_flush,old_decode=store.__init__,store.flush,store.decode_value
    old_set=dm.__setitem__
    if os.getenv('TL_WU38_ZSTD')!='1' or os.getenv('TL_MENU_PAYLOAD_REUSE')=='1' or os.getenv('TL_REPORT_CODEC_REUSE')=='1':
        raise RuntimeError('WU46 requires the original WU44 zstd report format')
    # Preserve original report-key encoder, including WU13 bounded key cache.
    key_bytes=old_set.__globals__.get('key_bytes',spool.encode)
    def init(self,*a,**kw):
        old_init(self,*a,**kw)
        self._batch_lanes=OrderedDict()
        self._batch_lane_bytes=0
        self._batch_lane_seen=OrderedDict()
        self._batch_active=kw.get('create',True)
        self._batch_zstd=zstd.ZstdCompressor(level=3)
    def setitem(self,key,value):
        if not getattr(self.s,'_batch_active',False):return old_set(self,key,value)
        self.s.put(self.group,key_bytes(key),Raw(spool.encode(value)))
    def lane_packet(self,packet):
        raw=spool.encode(packet);digest=hashlib.sha256(raw).digest()
        seen=self._batch_lane_seen
        if digest in seen:
            seen.move_to_end(digest);STATS['duplicate_lane_compressions_avoided']+=1
            return digest.hex()
        self._batch_lanes[digest]=raw;self._batch_lane_bytes+=len(raw)
        seen[digest]=None
        if len(seen)>8192:seen.popitem(last=False)
        if len(self._batch_lanes)>=4096 or self._batch_lane_bytes>=8*1024*1024:self.flush()
        return digest.hex()
    def decode(self,value):
        if isinstance(value,Raw):return spool.decode(value.data)
        if value.startswith(b'R') and value[1:33] in self._batch_lanes:self.flush()
        return old_decode(self,value)
    def flush(self):
        lanes=self._batch_lanes
        if not self.pending and not lanes:return old_flush(self)
        # Source payloads and shared lane packets are encoded in original Python
        # source order; only independent compression is batched. SQL order for
        # evidence (rowid order) remains original. No async durable commit.
        lane_items=list(lanes.items())
        payloads=[(k,v.data) for k,v in self.pending.items() if isinstance(v,Raw)]
        raw=[v for _,v in lane_items]+[v for _,v in payloads]
        t=time.perf_counter()
        if len(raw)>=128:
            frames=self._batch_zstd.multi_compress_to_buffer(raw,threads=2)
            encoded=[b'Z'+bytes(x) for x in frames]
            STATS['parallel_compression_batches']+=1
        else:
            encoded=[b'Z'+self._batch_zstd.compress(x) for x in raw]
        STATS['compression_seconds']+=time.perf_counter()-t
        STATS['compression_frames']+=len(raw)
        STATS['raw_bytes']+=sum(map(len,raw))
        if lane_items:
            self.db.executemany('INSERT OR IGNORE INTO lane_packets VALUES(?,?)',((k,encoded[i]) for i,(k,_) in enumerate(lane_items)))
            lanes.clear();self._batch_lane_bytes=0
        offset=len(lane_items)
        for i,(k,_) in enumerate(payloads):self.pending[k]=encoded[offset+i]
        # All ordinary receipt references remain exactly the original bytes.
        old_flush(self)
    store.__init__=init;store.flush=flush;store.decode_value=decode;store.lane_packet=lane_packet;dm.__setitem__=setitem
def receipt():return dict(STATS)
