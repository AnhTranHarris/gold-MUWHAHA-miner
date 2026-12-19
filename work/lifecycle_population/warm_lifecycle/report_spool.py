"""Disk-only matured evidence store. No order callback may read this store.
Typed non-pickle payload encoding, idempotent identity checks, transactional
frontier commits. Separate database for each replay; safe restart witnesses.
"""
from collections.abc import MutableMapping,Mapping
from pathlib import Path
from dataclasses import fields,is_dataclass
import sqlite3,json,struct,hashlib,zlib,os
import numpy as np

# Two known typed recipient structs; type names never dynamically imported.
def encode(value):
    arrays=[]
    def pack(v):
        if isinstance(v,np.ndarray):
            if v.dtype.hasobject:raise TypeError('object array in evidence')
            a=np.ascontiguousarray(v);i=len(arrays);arrays.append(a.tobytes())
            return ['a',i,v.dtype.str,list(v.shape)]
        if isinstance(v,np.generic):return pack(v.item())
        if v is None or isinstance(v,(str,int,float,bool)):return ['p',v]
        if isinstance(v,tuple):return ['t',[pack(x) for x in v]]
        if isinstance(v,list):return ['l',[pack(x) for x in v]]
        if isinstance(v,Mapping):return ['d',[[pack(k),pack(x)] for k,x in v.items()]]
        if is_dataclass(v) and type(v).__name__ in ('Receipt','JournalRecord'):
            return ['c',type(v).__name__,[pack(getattr(v,f.name)) for f in fields(v)]]
        raise TypeError(type(v))
    meta=json.dumps(pack(value),allow_nan=False,separators=(',',':')).encode()
    return struct.pack('<I',len(meta))+meta+b''.join(arrays)
def decode(raw):
    n=struct.unpack_from('<I',raw)[0];base=memoryview(raw);off=n+4
    meta=json.loads(base[4:off].tobytes())
    def unpack(v):
        nonlocal off
        tag=v[0]
        if tag=='p':return v[1]
        if tag=='a':
            dt=np.dtype(v[2]);shape=tuple(v[3]);size=int(np.prod(shape,dtype='i8'))*dt.itemsize
            a=np.frombuffer(base[off:off+size],dt).reshape(shape);off+=size;return a
        if tag in ('t','l'):
            xs=[unpack(x) for x in v[1]];return tuple(xs) if tag=='t' else xs
        if tag=='d':return {unpack(k):unpack(x) for k,x in v[1]}
        if tag=='c':
            from lifecycle_ordinary_consumers import Receipt,JournalRecord
            typ={'Receipt':Receipt,'JournalRecord':JournalRecord}[v[1]]
            return typ(*[unpack(x) for x in v[2]])
        raise ValueError(tag)
    out=unpack(meta)
    assert off==len(raw)
    return out

class EvidenceStore:
    def __init__(self,path,*,create=True):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        if create and self.path.exists():raise FileExistsError(self.path)
        if not create and not self.path.exists():raise FileNotFoundError(self.path)
        self.db=sqlite3.connect(self.path);self.pending={};self.pending_bytes=0
        self.codec=None
        if os.getenv('TL_REPORT_CODEC_REUSE')=='1':
            from .report_codec import Codec
            self.codec=Codec()
        self.compress=zlib.compress if self.codec is None else self.codec.compress
        self.decompress=zlib.decompress if self.codec is None else self.codec.decompress
        # Lossless reporting codec: retain canonical typed bytes, identities,
        # all matured recipient records, and existing transaction semantics.
        # Reader detects the codec regardless of runtime settings.
        _previous_decompress=self.decompress
        self._zstd_decoder=None
        def decode_codec(data):
            if data.startswith(b'Z'):
                if self._zstd_decoder is None:
                    import zstandard
                    self._zstd_decoder=zstandard.ZstdDecompressor()
                return self._zstd_decoder.decompress(data[1:])
            return _previous_decompress(data)
        self.decompress=decode_codec
        if create and os.getenv('TL_WU38_ZSTD')=='1':
            if self.codec is not None:raise ValueError('select exactly one report codec')
            import zstandard
            self._zstd_encoder=zstandard.ZstdCompressor(level=3)
            self.compress=lambda raw,level=1:b'Z'+self._zstd_encoder.compress(raw)
        self.frontier_codec=None
        if create and os.getenv('TL_WU50_REPORT_TRANSPORT')=='1':
            if os.getenv('TL_WU38_ZSTD')!='1' or self.codec is not None or os.getenv('TL_MENU_PAYLOAD_REUSE')=='1':
                raise ValueError('WU50 requires protected ordinary zstd report scope')
            from .wu50_report_transport import FrontierCodec
            self.frontier_codec=FrontierCodec(self._zstd_encoder)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('PRAGMA cache_size=-8192')
        self.db.execute('PRAGMA temp_store=FILE')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS evidence(
          group_id TEXT NOT NULL, key BLOB NOT NULL, value BLOB NOT NULL,
          PRIMARY KEY(group_id,key));
        CREATE TABLE IF NOT EXISTS lane_packets(
          digest BLOB PRIMARY KEY, value BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS frontiers(
          ordinal INTEGER PRIMARY KEY, records INTEGER NOT NULL);
        ''')
        self.menu_payload=None
        self.menu_payload_enabled=create and os.getenv('TL_MENU_PAYLOAD_REUSE')=='1'
    def map(self,group):
        if self.menu_payload_enabled and str(group).startswith('menu:'):
            from .menu_payload import SharedMenuMap,SharedPayloads
            if self.menu_payload is None:self.menu_payload=SharedPayloads(self)
            return SharedMenuMap(self,str(group))
        return DiskMap(self,str(group))
    def lane_packet(self,packet):
        raw=encode(packet);digest=hashlib.sha256(raw).digest()
        self.db.execute('INSERT OR IGNORE INTO lane_packets VALUES(?,?)',(digest,self.compress(raw,1)))
        return digest.hex()
    def decode_value(self,v):
        if v.startswith(b'M'):
            from .menu_payload import decode_menu_value
            return decode_menu_value(self,v)
        if v.startswith(b'R'):
            family=v[41:].decode('ascii');idx=struct.unpack_from('<q',v,33)[0]
            record=('receipt-ref',v[1:33].hex(),family,idx)
        elif v.startswith(b'U') and self.frontier_codec is not None:record=decode(v[1:])
        else:record=decode(self.decompress(v))
        if isinstance(record,tuple) and len(record)==4 and isinstance(record[0],str) and record[0]=='receipt-ref':
            from lifecycle_ordinary_consumers import Receipt
            _,digest,family,i=record
            row=self.db.execute('SELECT value FROM lane_packets WHERE digest=?',(bytes.fromhex(digest),)).fetchone()
            if row is None:raise ValueError('missing shared lane packet')
            key,lane,ident,hist,path,r1,recipient,teacher=decode(self.decompress(row[0]))
            source=self.map(f'source:{family}')[i]
            return Receipt(key,lane,ident,hist,path,r1,source,recipient,teacher)
        return record
    def put(self,group,key,value):
        ident=(group,key)
        if ident in self.pending:
            if self.pending[ident]!=value:raise ValueError('conflicting buffered evidence')
            return
        if self.frontier_codec is not None:self.frontier_codec.add(ident)
        self.pending[ident]=value;self.pending_bytes+=len(key)+len(value)
        if len(self.pending)>=4096 or self.pending_bytes>=8*1024*1024:self.flush()
    def contains(self,group,key):
        ident=(group,key)
        if ident in self.pending:return True
        if self.frontier_codec is not None and not self.frontier_codec.maybe(ident):
            self.frontier_codec.stats['negative_sql_lookups_avoided']+=1
            return False
        return self.db.execute('SELECT 1 FROM evidence WHERE group_id=? AND key=?',ident).fetchone() is not None
    def put_encoded(self,group,key,raw):
        self.put(group,key,b'U'+raw if self.frontier_codec is not None else self.compress(raw,1))
    def flush(self):
        if not self.pending:return
        rows=(self.frontier_codec.compress_rows(self.pending) if self.frontier_codec is not None else ((g,k,v) for (g,k),v in self.pending.items()))
        self.db.executemany('INSERT INTO evidence VALUES(?,?,?) ON CONFLICT(group_id,key) DO UPDATE SET value=CASE WHEN evidence.value=excluded.value THEN evidence.value ELSE NULL END',rows)
        self.pending.clear();self.pending_bytes=0
    def commit(self,ordinal):
        self.flush()
        last=self.db.execute('SELECT max(ordinal) FROM frontiers').fetchone()[0]
        if last is not None and ordinal<=last:raise ValueError('nonmonotonic report frontier')
        # Count through the index only at final receipt; no O(population) work per commit.
        self.db.execute('INSERT INTO frontiers VALUES(?,?)',(int(ordinal),-1))
        self.db.commit()
        if self.codec is not None:self.codec.clear()
        if self.menu_payload is not None:self.menu_payload.clear()
    def finish(self):
        self.flush();self.db.commit()
        if self.codec is not None:self.codec.clear()
        self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        result={'records':self.db.execute('SELECT count(*) FROM evidence').fetchone()[0],
                'frontiers':self.db.execute('SELECT count(*) FROM frontiers').fetchone()[0],
                'bytes':self.path.stat().st_size,
                'shared_lane_packets':self.db.execute('SELECT count(*) FROM lane_packets').fetchone()[0],
                'max_frontier':self.db.execute('SELECT max(ordinal) FROM frontiers').fetchone()[0]}
        if self.menu_payload is not None:result['shared_menu_payloads']=self.menu_payload.finish()
        if self.frontier_codec is not None:result['frontier_transport']=dict(self.frontier_codec.stats)
        return result
    def close(self):
        if self.codec is not None:self.codec.clear()
        if self.menu_payload is not None:self.menu_payload.clear()
        self.db.close()

class DiskMap(MutableMapping):
    """Identity keyed immutable record map, iteration in insertion order."""
    def __init__(self,store,group):self.s=store;self.group=group
    def __getitem__(self,key):
        k=encode(key);pending=self.s.pending.get((self.group,k))
        if pending is not None:return self.s.decode_value(pending)
        row=self.s.db.execute('SELECT value FROM evidence WHERE group_id=? AND key=?',(self.group,k)).fetchone()
        if row is None:raise KeyError(key)
        return self.s.decode_value(row[0])
    def __contains__(self,key):
        k=encode(key);return self.s.contains(self.group,k)
    def __setitem__(self,key,value):
        k=encode(key);self.s.put_encoded(self.group,k,encode(value))
    def receipt_ref(self,key,digest,source):
        self.s.put(self.group,encode(key),b'R'+bytes.fromhex(digest)+struct.pack('<q',source.index)+source.family.encode('ascii'))
    def __delitem__(self,k):raise TypeError('immutable report evidence')
    def __iter__(self):
        self.s.flush()
        for k, in self.s.db.execute('SELECT key FROM evidence WHERE group_id=? ORDER BY rowid',(self.group,)):yield decode(k)
    def items(self):
        self.s.flush()
        for k,v in self.s.db.execute('SELECT key,value FROM evidence WHERE group_id=? ORDER BY rowid',(self.group,)):yield decode(k),self.s.decode_value(v)
    def values(self):
        for _,v in self.items():yield v
    def __len__(self):
        self.s.flush()
        return self.s.db.execute('SELECT count(*) FROM evidence WHERE group_id=?',(self.group,)).fetchone()[0]

class DiskSequence:
    """Append-only ordered membership, retaining repeated identities if present."""
    def __init__(self,table):self.table=table;self.n=len(table)
    def append(self,v):self.table[self.n]=v;self.n+=1
    def __iter__(self):return self.table.values()
    def __len__(self):return self.n
