"""Durable memoization of exact frozen inference for accelerated replay.

This is NOT a serialized trading heap. On restart the native chronological
event stream and all adaptive/teacher callbacks are replayed, while purely
functional frozen V6/V7/V8 calculations may use byte-keyed verified results.
The cache is local, bounded and optional. No raw tick data is stored.
"""
from pathlib import Path
import hashlib,sqlite3,sys,time,json,platform,importlib.metadata,os,io
import numpy as np

def fingerprint(W,root):
    h=hashlib.sha256()
    def add(b):
        h.update(len(b).to_bytes(8,'little'));h.update(b)
    info={'python':sys.version,'machine':platform.machine(),'platform':platform.platform(),
          'blas':np.__config__.CONFIG,'packages':{k:importlib.metadata.version(k) for k in ('numpy','scipy','scikit-learn','lightgbm','joblib','numba','torch')}}
    cpu=Path('/proc/cpuinfo')
    if cpu.exists():
        info['cpu_flags']=next((s for s in cpu.read_text().splitlines() if s.startswith('flags')), '')
    add(json.dumps(info,sort_keys=True,default=str).encode())
    # Pin the exact frozen model inputs, their original formula code and
    # actively installed model wrappers. No data or report files are needed.
    paths=[W/'r34_source.py',*(W/f'v{i}_source.py' for i in (6,7,8)),
           root/'speed/dispatch_exact.py',root.parent/'native_profit_baseline/wu10/lgbm_fast.py',Path(__file__)]
    for i in (4,5,6,7,8):
        paths.extend(x for x in (W/f'original_v{i}').rglob('*') if x.is_file() and x.suffix in ('.py','.joblib','.npz','.npy','.json','.csv','.txt','.pkl'))
    for p in sorted(set(paths)):
        add(str(p.relative_to(root.parent.parent) if p.is_relative_to(root.parent.parent) else p.name).encode())
        with p.open('rb') as f:add(hashlib.file_digest(f,'sha256').digest())
    return h.hexdigest()
def key_args(identity,tag,args,kwargs):
    h=hashlib.sha256()
    def add(b):
        h.update(len(b).to_bytes(8,'little'));h.update(b)
    add(identity.encode());add(tag.encode())
    def arg(v):
        if type(v) is np.ndarray and not v.dtype.hasobject:
            add(b'ndarray');add(repr((v.dtype.str,v.dtype.descr,v.shape,v.strides)).encode());add(v.tobytes())
        elif isinstance(v,(int,float,str,bool,type(None),np.integer,np.floating)):
            add(type(v).__name__.encode());add(repr(v).encode())
        else:raise TypeError('non-frozen memo input')
    for a in args:arg(a)
    for k,v in sorted(kwargs.items()):add(k.encode());arg(v)
    return h.digest()
class FrozenMemo:
    def __init__(self,path,identity,max_bytes=256*1024**2):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self.identity=identity;self.limit=max_bytes;self.hits=0;self.misses=0;self.skipped=0
        self.db=sqlite3.connect(self.path,timeout=30)
        self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('CREATE TABLE IF NOT EXISTS result (k BLOB PRIMARY KEY, value BLOB NOT NULL, digest BLOB NOT NULL) WITHOUT ROWID')
        self.db.commit()
        self.used=int(self.db.execute('SELECT COALESCE(SUM(length(value)+length(k)+length(digest)),0) FROM result').fetchone()[0])
    def wrap(self,tag,fn):
        def calculate(*args,**kwargs):
            try:k=key_args(self.identity,tag,args,kwargs)
            except TypeError:
                self.skipped+=1;return fn(*args,**kwargs)
            r=self.db.execute('SELECT value,digest FROM result WHERE k=?',(k,)).fetchone()
            if r is not None:
                v,d=r
                if hashlib.sha256(v).digest()!=d:raise RuntimeError('Invalid persistent frozen inference checksum')
                out=np.load(io.BytesIO(v),allow_pickle=False)
                if os.getenv('TL_FROZEN_MEMO_PARITY')=='1':
                    ref=fn(*args,**kwargs)
                    if not (out.dtype==ref.dtype and out.shape==ref.shape and out.tobytes()==ref.tobytes()):raise RuntimeError('Frozen memo reference mismatch')
                self.hits+=1;return out
            out=fn(*args,**kwargs);self.misses+=1
            if type(out) is not np.ndarray or out.dtype.hasobject:return out
            b=io.BytesIO();np.save(b,out,allow_pickle=False);value=b.getvalue();n=len(value)+64
            if self.used+n<=self.limit:
                self.db.execute('INSERT OR IGNORE INTO result VALUES(?,?,?)',(k,value,hashlib.sha256(value).digest()));self.used+=n
            return out
        return calculate
    def checkpoint(self):
        self.db.commit()
        # Commit a bounded WAL to the same local file; no inferred native heap.
        self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        return dict(identity=self.identity,hits=self.hits,misses=self.misses,skipped=self.skipped,logical_cache_bytes=self.used,limit_bytes=self.limit,scope='frozen inference only; native state is replayed')
    def close(self):
        self.checkpoint();self.db.close()
def install(ns,W,D,path):
    memo=FrozenMemo(path,fingerprint(W,D),max_bytes=int(os.getenv('TL_FROZEN_MEMO_MAX_BYTES',str(256*1024**2))))
    for tag in ('v6','v7','v8'):
        obj=ns[tag];obj.calculate=memo.wrap(tag,obj.calculate)
    return memo
