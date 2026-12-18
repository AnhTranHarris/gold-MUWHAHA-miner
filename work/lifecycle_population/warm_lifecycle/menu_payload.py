"""Content-exact report-only menu payload sharing, preserving each lane identity.
No forecast, order or learner input can read the evidence store. Every original
recipient tuple remains reconstructible byte-for-byte, including dtype/shape.
"""
from collections import Counter
import hashlib
import numpy as np
from .report_spool import DiskMap,encode,decode

MAX_BYTES=2*1024*1024
MAX_ENTRIES=2048
class SharedPayloads:
    def __init__(self,store):
        self.store=store;self.cache={};self.bytes=0;self.stats=Counter()
        store.db.execute('CREATE TABLE IF NOT EXISTS menu_payloads(digest BLOB PRIMARY KEY,value BLOB NOT NULL) WITHOUT ROWID')
    def clear(self):
        self.cache.clear();self.bytes=0
    def reference(self,family,payload):
        # Exact bytes/dtype/shape key, not a forecast similarity or guessed
        # source identity. Python hash collisions are checked by equality.
        key=(family,tuple((a.dtype.str,a.shape,a.tobytes()) for a in payload))
        found=self.cache.get(key)
        if found is not None:
            digest,n=found;self.stats['frontier_exact_payload_hits']+=1
        else:
            raw=encode(payload);n=len(raw);digest=hashlib.sha256(raw).digest()
            compressed=self.store.compress(raw,1)
            # A conflicting digest cannot silently substitute any payload.
            self.store.db.execute('INSERT INTO menu_payloads VALUES(?,?) ON CONFLICT(digest) DO UPDATE SET value=CASE WHEN menu_payloads.value=excluded.value THEN menu_payloads.value ELSE NULL END',(digest,compressed))
            self.stats['payload_compressions']+=1
            size=sum(len(a[2])+256 for a in key[1])+len(family)+256
            if size<=MAX_BYTES:
                if self.bytes+size>MAX_BYTES or len(self.cache)>=MAX_ENTRIES:self.clear()
                self.cache[key]=(digest,n);self.bytes+=size
                self.stats['peak_cache_accounted_bytes']=max(self.stats['peak_cache_accounted_bytes'],self.bytes)
                self.stats['peak_cache_entries']=max(self.stats['peak_cache_entries'],len(self.cache))
        self.stats['menu_records']+=1;self.stats['original_payload_bytes_requested']+=n
        if found is not None:self.stats['duplicate_payload_encoding_bytes_avoided']+=n
        return digest
    def finish(self):
        self.clear()
        n,b=self.store.db.execute('SELECT count(*),coalesce(sum(length(value)),0) FROM menu_payloads').fetchone()
        return dict(self.stats,unique_payloads=n,unique_compressed_bytes=b)

class SharedMenuMap(DiskMap):
    def __setitem__(self,key,value):
        family=self.group.rsplit(':',1)[-1]
        # Guard the historical ABI; unsupported research records keep the
        # original encode path, never a lossy or partial representation.
        expected={'HFT7':((71,'i4'),(213,'f4')),'HFT9':((71,'i4'),(213,'f4')),'PLERCI':((65,'f4'),)}.get(family)
        if expected is None or not isinstance(value,tuple) or len(value)!=2+len(expected):
            self.s.menu_payload.stats['fallbacks']+=1;return super().__setitem__(key,value)
        arrays=value[2:]
        if not all(type(a) is np.ndarray and a.shape==(w,) and a.dtype==np.dtype(dt) for a,(w,dt) in zip(arrays,expected)):
            self.s.menu_payload.stats['fallbacks']+=1;return super().__setitem__(key,value)
        digest=self.s.menu_payload.reference(family,arrays)
        # Independent recipient ID and original native metadata are never
        # shared or omitted; stored exactly as originally encoded.
        metadata=self.s.compress(encode(value[:2]),1)
        kb=DiskMap.__setitem__.__globals__.get('key_bytes',encode)(key)
        self.s.put(self.group,kb,b'M'+digest+metadata)
        self.s.menu_payload.stats['compressed_metadata_bytes']+=len(metadata)

def decode_menu_value(store,v):
    if len(v)<34 or not v.startswith(b'M'):raise ValueError('invalid menu reference')
    digest=v[1:33];row=store.db.execute('SELECT value FROM menu_payloads WHERE digest=?',(digest,)).fetchone()
    if row is None:raise ValueError('missing shared menu payload')
    raw=store.decompress(row[0])
    if hashlib.sha256(raw).digest()!=digest:raise ValueError('shared menu payload checksum mismatch')
    metadata=decode(store.decompress(v[33:]));payload=decode(raw)
    if not isinstance(metadata,tuple) or len(metadata)!=2 or not isinstance(payload,tuple):raise ValueError('invalid shared menu value')
    return metadata+payload
