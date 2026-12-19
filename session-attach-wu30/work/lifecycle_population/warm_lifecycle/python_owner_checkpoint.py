"""Stream full received Python specialist owners and independently rebuild native handles.
Frozen model objects, code, quote tape, and callbacks remain bound to the destination.
"""
import base64,ctypes as C,gzip,hashlib,json,os
from pathlib import Path
from collections import Counter,OrderedDict
import numpy as np
from . import python_inference_state as py
W=Path(__file__).resolve().parent
FIELDS={
    'v12':('rows','received_months','peer_cache','hier_cache','meta_cache'),
    'v13':('byid','month'),
    'v14':('byid','month','slots','last','full','full_dt','parent_ends'),
    'v15':('byid','month','slots','last','parent_slot','parent_last','offer_ids','offer_dt'),
    'v16':('rows','ids','times','month','slots','fixed','pc','r99_query_count'),
    'v17':('rows','ids','month','slots'),
    'v18':('ids','month','slots'),
    'v19':('origin',), 'v20':('wait',), 'v21':('wait',),
}
NATIVE={'v13':('v13_owner_state.so','wu30_v13_export','wu30_v13_import','v13_router_free'),
        'cohort':('v18_owner_state.so','wu30_v18_cohort_export','wu30_v18_cohort_import','v18_cohort_free'),
        'probe':('v18_owner_state.so','wu30_v18_probe_export','wu30_v18_probe_import','v18_probe_free')}
def setup(ns):
    """Install equivalent isolated libraries before receiving the first quote."""
    v13,v18=ns['v13'],ns['v18']
    if v13.stream or v18.all.n or any(b.n for b in v18.buff):raise RuntimeError('specialist attachment not pristine')
    v13.streamlib=C.CDLL(str(W/'v13_owner_state.so'));v13._bind_stream()
    old=v18.mem
    for h in v18.ch.flat:old.v18_cohort_free(int(h))
    old.v18_probe_free(v18.ph);del v18.ch
    v18.mem=C.CDLL(str(W/'v18_owner_state.so'))
    for n in ('v18_cohort_new','v18_cohort_free','v18_cohort_step','v18_probe_new','v18_probe_free','v18_probe_step'):
        a,b=getattr(old,n),getattr(v18.mem,n);b.argtypes=a.argtypes;b.restype=a.restype
    v18.reset()
def native_bind(kind,lib=None):
    filename,ex,im,free=NATIVE[kind]
    lib=lib or C.CDLL(str(W/filename));e=getattr(lib,ex);e.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64];e.restype=C.c_int64
    i=getattr(lib,im);i.argtypes=[C.c_void_p,C.c_uint64];i.restype=C.c_void_p
    f=getattr(lib,free);f.argtypes=[C.c_void_p];f.restype=None
    return lib,e,i,f
def native_export(e,h):
    n=e(int(h),None,0)
    if not 0<n<=py.MAX_BYTES:raise RuntimeError(f'specialist export size {n}')
    b=C.create_string_buffer(n)
    if e(int(h),b,n)!=n:raise RuntimeError('specialist export failed')
    return b.raw
def native_import(e,i,f,data):
    b=C.create_string_buffer(data,len(data));h=i(b,len(data))
    if not h:raise RuntimeError('specialist import rejected')
    try:
        if native_export(e,h)!=data:raise RuntimeError('new native owner differs')
    except BaseException:
        f(h);raise
    return h
def row(f,value):
    b=json.dumps(py.encode(value),separators=(',',':'),ensure_ascii=True).encode()
    if len(b)>py.MAX_BYTES:raise ValueError('specialist line bound')
    f.write(b+b'\n')
def readrow(f):
    b=f.readline(py.MAX_BYTES+1)
    if not b or len(b)>py.MAX_BYTES or not b.endswith(b'\n'):raise ValueError('truncated specialist stream')
    v=py.decode(json.loads(b))
    if json.dumps(py.encode(v),separators=(',',':'),ensure_ascii=True).encode()+b'\n'!=b:raise ValueError('noncanonical specialist line')
    return v
def field(f,name,value):
    if isinstance(value,dict):
        row(f,(name,'counter' if isinstance(value,Counter) else 'ordered' if isinstance(value,OrderedDict) else 'dict',len(value)))
        for k,v in value.items():row(f,(k,v))
    elif isinstance(value,list):
        row(f,(name,'list',len(value)))
        for v in value:row(f,v)
    else:row(f,(name,'scalar',value))
def readfield(f):
    name,kind,v=readrow(f)
    if kind in ('dict','list','counter','ordered'):
        if type(v)!=int or not 0<=v<=100000000:raise ValueError('collection bound')
        if kind=='list':v=[readrow(f) for _ in range(v)]
        else:
            d={}
            for _ in range(v):
                k,x=readrow(f)
                if k in d:raise ValueError('duplicate source id')
                d[k]=x
            v=Counter(d) if kind=='counter' else OrderedDict(d) if kind=='ordered' else d
    elif kind!='scalar':raise ValueError('unsupported field kind')
    return name,v
BUF_FIELDS=('dt','t','p','y','keys','z')
def writebuffer(f,name,b,allbuf):
    row(f,(name,b.n,b.cap))
    for k in BUF_FIELDS+(('pro',) if allbuf else ('o','e')):
        a=getattr(b,k);axis=1 if k in ('o','e') else 0
        row(f,(k,axis,(b.n+1023)//1024))
        for start in range(0,b.n,1024):
            sl=[slice(None)]*a.ndim;sl[axis]=slice(start,min(start+1024,b.n));row(f,np.ascontiguousarray(a[tuple(sl)]))
def readbuffer(f):
    name,n,cap=readrow(f)
    if not 0<=n<=cap<=100000000:raise ValueError('buffer bounds')
    arr={}
    for expected in BUF_FIELDS+(('pro',) if name=='all' else ('o','e')):
        k,axis,count=readrow(f)
        if k!=expected or count!=(n+1023)//1024:raise ValueError('buffer chunks')
        blocks=[readrow(f) for _ in range(count)];arr[k]=(axis,blocks)
    return name,n,cap,arr
def save(path,ns,end):
    v13,v18=ns['v13'],ns['v18'];info={}
    with Path(path).open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=1) as f:
        row(f,('TL_WU30_PYOWNER1',int(end),len(FIELDS)))
        for owner,names in FIELDS.items():
            obj=ns[owner];present=[k for k in names if hasattr(obj,k)]
            row(f,(owner,present))
            for k in present:field(f,k,getattr(obj,k))
            if owner=='v13':field(f,'active_row_ids',[r['d'] for r in obj.rows])
            info[owner]=len(getattr(obj,'rows',getattr(obj,'byid',getattr(obj,'ids',getattr(obj,'origin',getattr(obj,'wait',[]))))))
        for name,b,allbuf in [('all',v18.all,True),('buy',v18.buff[0],False),('sell',v18.buff[1],False)]:writebuffer(f,name,b,allbuf)
        handles=[('v13',int(h)) for h in v13.stream]+[('cohort',int(h)) for h in v18.ch.flat]+[('probe',int(v18.ph))]
        row(f,len(handles))
        for kind,h in handles:
            lib=v13.streamlib if kind=='v13' else v18.mem
            _,e,_,_=native_bind(kind,lib);data=native_export(e,h);row(f,(kind,base64.b64encode(data).decode()))
        row(f,'END')
    info.update(native_v13=len(v13.stream),native_v18_cohort=int(v18.ch.size),native_v18_probe=1,v18_all=v18.all.n)
    return info
def load(path,end,ns=None):
    """Decode into new owners. In offline mode independently validate native
    handle bytes, immediately freeing every imported handle."""
    decoded={};handles=[];buffers=[];spec={}
    try:
        with gzip.open(path,'rb') as f:
            if readrow(f)!=('TL_WU30_PYOWNER1',end,len(FIELDS)):raise ValueError('Python owner scope')
            for owner,names in FIELDS.items():
                key,present=readrow(f)
                if key!=owner or present!=[k for k in names if k in present]:raise ValueError('owner field set')
                d={}
                for k in present:
                    nm,v=readfield(f)
                    if nm!=k:raise ValueError('owner field order')
                    d[k]=v
                if owner=='v13':
                    nm,v=readfield(f)
                    if nm!='active_row_ids':raise ValueError('V13 row index')
                    d['rows']=[d['byid'][k] for k in v]
                decoded[owner]=d
            for name in ('all','buy','sell'):
                b=readbuffer(f)
                if b[0]!=name:raise ValueError('buffer order')
                buffers.append(b)
            n=readrow(f)
            if not 11<=n<=33:raise ValueError('native handle count')
            for _ in range(n):
                kind,b64=readrow(f)
                if kind not in NATIVE:raise ValueError('native owner kind')
                data=base64.b64decode(b64,validate=True)
                lib=None if ns is None else ns['v13'].streamlib if kind=='v13' else ns['v18'].mem
                lib,e,i,free=spec.setdefault(kind,native_bind(kind,lib))
                h=native_import(e,i,free,data);handles.append((kind,h,free))
            if readrow(f)!='END' or f.read(1):raise ValueError('specialist stream suffix')
        if [k for k,_,_ in handles].count('cohort')!=10 or handles[-1][0]!='probe':raise ValueError('V18 native handle topology')
        if ns is None:return len(handles)
        # Validate owner dimensions and allocate new destination buffers first.
        v13,v18=ns['v13'],ns['v18'];new=[]
        for name,n,cap,arrays in buffers:
            b=type(v18.all)(cap);b.n=n
            for k,(axis,blocks) in arrays.items():
                dest=getattr(b,k);pos=0
                for a in blocks:
                    sl=[slice(None)]*dest.ndim;sl[axis]=slice(pos,pos+a.shape[axis]);dest[tuple(sl)]=a;pos+=a.shape[axis]
                if pos!=n:raise ValueError('buffer size mismatch')
            new.append(b)
        h13=[h for k,h,_ in handles if k=='v13'];h18=[h for k,h,_ in handles if k=='cohort'];hp=handles[-1][1]
        if len(h13)!=len(v13.stream) or len(h18)!=v18.ch.size:raise ValueError('specialist handle count mismatch')
        for owner,d in decoded.items():
            for k,v in d.items():setattr(ns[owner],k,v)
        old13=v13.stream;old18=v18.ch;oldp=v18.ph
        v13.stream=h13;v18.ch=np.array(h18,dtype='uint64').reshape(old18.shape);v18.ph=hp;v18.all=new[0];v18.buff=new[1:]
        handles.clear() # new objects now owned by the live specialists
        for h in old13:v13.streamlib.v13_router_free(h)
        for h in old18.flat:v18.mem.v18_cohort_free(int(h))
        v18.mem.v18_probe_free(oldp)
        return len(h13)+len(h18)+1
    finally:
        for k,h,free in handles:free(h)
