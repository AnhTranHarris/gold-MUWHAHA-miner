"""Portable acceleration-component state only, NEVER full native state.

No duplicated quote/sequence tape. On restore, the independent native
receiver must prove the same source/tape scope and native frontier, then
supply exact historical prefixes. Cryptographic byte-level witnesses are
checked before any saved state can be used; mismatch is a hard refusal.
The original native C++ heap and lifecycle state require separate recovery.
"""
import hashlib,json,os,uuid
from pathlib import Path
import numpy as np

def digest(a):
    a=np.ascontiguousarray(a)
    h=hashlib.sha256()
    h.update(str(a.dtype).encode());h.update(str(a.shape).encode())
    h.update(memoryview(a).cast('B'))
    return h.hexdigest()

def describe(prefix,n):
    assert 0<=n<=prefix.n
    return [digest(a[:n]) for a in prefix.buffers] if n else []

def verify(witness,arrays,n):
    if n==0:return
    if len(witness)!=len(arrays) or any(len(a)<n for a in arrays):
        raise ValueError('Missing native prefix for acceleration capsule')
    if [digest(a[:n]) for a in arrays]!=witness:
        raise ValueError('Native prefix differs from captured acceleration state')

def save(path,scope_bytes,frontier,global_online,local_online,compact):
    """Atomically write one bounded component capsule at a committed block."""
    if global_online.state is None or local_online.state is None:return False
    arrays={};manifest=dict(schema=1,scope=hashlib.sha256(scope_bytes).hexdigest(),
        frontier=int(frontier),native_heap_serialized=False,online={})
    for name,obj in [('global',global_online),('local',local_online)]:
        if obj.kind!=name or not obj.last_only:raise ValueError('Only last-output original online step is supported')
        state=obj.state;j=int(state[-1]);n=int(obj.n)
        assert obj.static.n==n and obj.labels.n==j and 0<=j<=n
        manifest['online'][name]=dict(n=n,j=j,static_hash=describe(obj.static,n),labels_hash=describe(obj.labels,j),parts=len(state))
        for i,value in enumerate(state):arrays[f'{name}_{i}']=np.asarray(value)
    n=int(compact.n);manifest['compact']=dict(n=n,hashes=describe(compact.prefix,n))
    arrays['p']=compact.p[:n].copy();arrays['g']=compact.g[:n].copy()
    manifest['array_hashes']={name:digest(value) for name,value in arrays.items()}
    arrays['manifest']=np.frombuffer(json.dumps(manifest,sort_keys=True).encode(),dtype='u1')
    path=Path(path);tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('wb') as f:
            np.savez_compressed(f,**arrays);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path);fd=os.open(path.parent,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:tmp.unlink(missing_ok=True)
    return True

def read(path,scope_bytes,frontier):
    with np.load(path,allow_pickle=False) as ar:
        m=json.loads(ar['manifest'].tobytes())
        if m.get('schema')!=1 or m.get('native_heap_serialized') is not False or m.get('scope')!=hashlib.sha256(scope_bytes).hexdigest() or m.get('frontier')!=int(frontier):
            raise ValueError('Acceleration capsule scope or independently verified native frontier mismatch')
        values={k:ar[k].copy() for k in ar.files if k!='manifest'}
    if set(m.get('array_hashes',{}))!=set(values) or any(digest(value)!=m['array_hashes'][name] for name,value in values.items()):
        raise ValueError('Acceleration capsule numerical payload integrity mismatch')
    return m,values

class PendingOnline:
    """Hydrate only after receiving the exact continuation prefix."""
    def __init__(self,core,entry,state):
        self.core=core;self.entry=entry;self.state=state;self.ready=False
    def __call__(self,*args):
        if not self.ready:
            a=tuple(np.ascontiguousarray(x) for x in args);n=self.entry['n'];j=self.entry['j']
            if len(a[0])-1<n or not 0<=j<=n:raise ValueError('Native chronological continuation required')
            static=(*a[:3],a[-1]);labels=a[3:-1]
            verify(self.entry['static_hash'],static,n)
            verify(self.entry['labels_hash'],labels,j)
            init=self.core.initial(a)
            if len(init)!=len(self.state):raise ValueError('Online state shape')
            state=[]
            for expected,actual in zip(init,self.state):
                if isinstance(expected,np.ndarray):
                    if expected.shape!=actual.shape or expected.dtype!=actual.dtype:raise ValueError('Online state dtype/shape')
                    state.append(actual.copy())
                elif actual.ndim==0:state.append(type(expected)(actual.item()))
                else:raise ValueError('Online state scalar')
            if state[-1]!=j:raise ValueError('Consumed frontier mismatch')
            self.core.reset();self.core.state=tuple(state);self.core.n=n
            self.core.static.append(static,n);self.core.labels.append(labels,j)
            self.ready=True
        return self.core(*args)

class PendingCompact:
    def __init__(self,core,entry,p,g):
        self.core=core;self.entry=entry;self.p=p;self.g=g;self.ready=False
    def __call__(self,raw,seq,meta,*args):
        if not self.ready:
            n=self.entry['n']
            if len(raw)<n or self.p.shape!=(n,4) or self.g.shape!=(n,) or self.p.dtype!=np.float64 or self.g.dtype!=np.int64:
                raise ValueError('Compact local state shape or chronological continuation mismatch')
            verify(self.entry['hashes'],(raw,seq,meta),n)
            self.core.allocate(n+1);self.core.prefix.append((raw,seq,meta),n)
            self.core.p[:n]=self.p;self.core.g[:n]=self.g
            self.core.t[:n]=meta[:n,1];self.core.dt[:n]=meta[:n,0];self.core.n=n;self.ready=True
        return self.core(raw,seq,meta,*args)

def restore(path,scope_bytes,verified_native_frontier,global_online,local_online,compact):
    """Research component restore; not wired to a cold MT5/native restart."""
    m,arrays=read(path,scope_bytes,verified_native_frontier);wrappers=[]
    for name,core in [('global',global_online),('local',local_online)]:
        if core.kind!=name or not core.last_only or core.state is not None:
            raise ValueError('Restore requires fresh compatible online object')
        x=m['online'][name];state=[arrays[f'{name}_{i}'] for i in range(x['parts'])]
        wrappers.append(PendingOnline(core,x,state))
    if compact.n or compact.prefix.n:raise ValueError('Restore requires fresh compact local object')
    compact.online=wrappers[1]
    return wrappers[0],PendingCompact(compact,m['compact'],arrays['p'],arrays['g'])

_last_capture=-1
_auto_pause_seen=False
def maybe_capture(out,frontier,components):
    """A single overwritten local capsule, not continual duplicate archives."""
    global _last_capture,_auto_pause_seen
    if os.getenv('TL_SPEED8_CAPSULE','1')!='1':return False
    out=Path(out);every=int(os.getenv('TL_SPEED8_CAPSULE_INTERVAL','1000000'))
    pause_at=int(os.getenv('TL_PAUSE_AT','0'))
    forced=(out/'PAUSE').exists() or (out/'STOP').exists() or (pause_at>0 and frontier>=pause_at and not _auto_pause_seen)
    due=every>0 and (frontier//every>max(0,_last_capture)//every)
    if frontier==_last_capture or not (forced or due):return False
    try:
        ok=save(out/'speed8_v5_component_state.npz',(out/'restart_scope.json').read_bytes(),frontier,*components)
    except OSError as exc:
        # The normal original trade journal and checkpoint still proceed.
        print(f'Speed8 component capsule write failed: {exc}',flush=True);return False
    if ok:
        _last_capture=frontier
        if pause_at>0 and frontier>=pause_at:_auto_pause_seen=True
    return ok
