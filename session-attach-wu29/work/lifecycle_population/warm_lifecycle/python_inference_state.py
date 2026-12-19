"""Portable, explicit received-specialist state; no pickle or model/quote archive."""
from collections import Counter,OrderedDict
import base64, hashlib, json, struct
import numpy as np
MAX_BYTES=32*1024*1024

def encode(v):
    if v is None or type(v) in (str,int,bool):return v
    if type(v) is float:return ['float64',struct.pack('<d',v).hex()]
    if isinstance(v,np.generic):
        return ['scalar',encode(np.asarray(v))]
    if isinstance(v,np.ndarray):
        if v.dtype.hasobject or v.dtype.fields or v.dtype.kind not in 'biuf':raise ValueError('unsupported specialist array')
        a=np.ascontiguousarray(v); dt=a.dtype.newbyteorder('<'); a=a.astype(dt,copy=False)
        return ['ndarray',dt.str,list(v.shape),bool(v.flags.writeable),base64.b64encode(a.tobytes()).decode('ascii')]
    if isinstance(v,(Counter,OrderedDict,dict)):
        kind='counter' if isinstance(v,Counter) else 'ordered' if isinstance(v,OrderedDict) else 'dict'
        return [kind,[[encode(k),encode(x)] for k,x in v.items()]]
    if isinstance(v,(tuple,list)):return ['tuple' if isinstance(v,tuple) else 'list',[encode(x) for x in v]]
    if isinstance(v,set):
        x=[encode(i) for i in v];return ['set',sorted(x,key=lambda a:json.dumps(a,separators=(',',':')))]
    raise TypeError(f'unsupported specialist type {type(v)}')
def decode(v):
    if v is None or type(v) in (str,int,bool):return v
    if not isinstance(v,list) or not v:raise ValueError('bad specialist value')
    tag,*x=v
    if tag=='float64':return struct.unpack('<d',bytes.fromhex(x[0]))[0]
    if tag=='scalar':return decode(x[0])[()]
    if tag=='ndarray':
        dt,shape,write,b64=x;dt=np.dtype(dt)
        if dt.kind not in 'biuf' or dt.itemsize>8 or dt.hasobject or len(shape)>5 or any(type(i)!=int or i<0 for i in shape):raise ValueError('array type')
        size=dt.itemsize
        for n in shape:size*=n
        if size>MAX_BYTES:raise ValueError('array bound')
        b=base64.b64decode(b64,validate=True)
        if len(b)!=size:raise ValueError('array bytes')
        a=np.frombuffer(b,dt).copy().reshape(shape);a.setflags(write=bool(write));return a
    if tag in ('dict','ordered','counter'):
        d=Counter() if tag=='counter' else OrderedDict() if tag=='ordered' else {}
        for k,v in x[0]:
            k=decode(k)
            if k in d:raise ValueError('duplicate key')
            d[k]=decode(v)
        return d
    if tag in ('tuple','list','set'):
        s=[decode(i) for i in x[0]]
        return tuple(s) if tag=='tuple' else set(s) if tag=='set' else s
    raise ValueError('unsupported tag')
def pack(s):
    d=json.dumps(encode(s),ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()
    if len(d)>MAX_BYTES:raise ValueError('specialist checkpoint bound')
    return d
def unpack(d):
    if not 0<len(d)<=MAX_BYTES:raise ValueError('specialist checkpoint size')
    s=decode(json.loads(d))
    if s['schema']!='TL_WU29_PY1' or s['frontier']<1 or pack(s)!=d:raise ValueError('noncanonical specialist checkpoint')
    return s
def snapshot(pair,end):
    r99,r61=pair.r99,pair.r61
    v12,v16=r61.v12,pair.v16
    if v12 is None or v16 is None:raise RuntimeError('received callback state unbound')
    # Active contracts only. Completed source population stays in its original
    # owner because existing learners can query it; it is not copied to disk.
    a12=OrderedDict((k,v) for k,v in v12.rows.items() if v.get('label') is None)
    a16=OrderedDict((i,v) for i,v in enumerate(v16.rows) if not v.get('mature',False))
    r=dict(schema='TL_WU29_PY1',frontier=int(end),month=int(r99.month),r99=dict(rows=r99.rows,slots=r99.slots,z=r99.z,stats=r99.stats,last=r99.last),r61=dict(stats=r61.stats,cutoff=r61.cutoff),
        v12=dict(total=len(v12.rows),active=a12,received_months=v12.received_months),
        v16=dict(total=len(v16.rows),active=a16,month=v16.month,slots=v16.slots,fixed=v16.fixed,pc=v16.pc,r99_query_count=v16.r99_query_count),
        guard_spool=None if r99.guard_spool is None else dict(count=r99.guard_spool.count,last=r99.guard_spool.last))
    return r
def capture(pair,end):
    s=snapshot(pair,end);return pack(s),dict(frontier=end,r99_rows=len(s['r99']['rows']),v12_active=len(s['v12']['active']),v16_active=len(s['v16']['active']),v12_total=s['v12']['total'],v16_total=s['v16']['total'])
def replace(pair,end,data):
    s=unpack(data)
    # Validate all callbacks, frontier, immutable source owner and state bytes
    # before the replacement. Archive, source policies, spools and bindings
    # remain connected. No replay or retraining is performed.
    if pack(snapshot(pair,end))!=data:raise ValueError('specialist frontier or state mismatch')
    r99,r61=pair.r99,pair.r61;v12,v16=r61.v12,pair.v16
    for k,v in s['r99'].items():setattr(r99,k,v)
    r61.stats=s['r61']['stats']
    v12.received_months=s['v12']['received_months']
    # Preserve identity of row dictionaries that other cooperative consumers
    # may already reference; replace only serialized active payload contents.
    for k,v in s['v12']['active'].items():v12.rows[k].update(v)
    for i,v in s['v16']['active'].items():v16.rows[i].update(v)
    for k in ('slots','fixed','pc','r99_query_count'):setattr(v16,k,s['v16'][k])
    if pack(snapshot(pair,end))!=data:raise RuntimeError('Python specialist restore mismatch')
