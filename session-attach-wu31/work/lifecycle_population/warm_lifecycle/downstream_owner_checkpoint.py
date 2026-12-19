"""WU31 explicit downstream owner codec. Read-only frozen assets, executable
callbacks, native pointer identities and the received tape are never serialized.
The report journal is backed up independently using SQLite's transactional API.
"""
import gzip,json,os,hashlib,sqlite3
from collections import Counter,OrderedDict,defaultdict
from types import MappingProxyType
from pathlib import Path
import numpy as np
from . import python_inference_state as py

def enc(v):
    if isinstance(v,MappingProxyType):return ['proxy',[[enc(k),enc(x)] for k,x in v.items()]]
    if isinstance(v,defaultdict):
        names={None:'none',list:'list',set:'set',dict:'dict',int:'int'}
        if v.default_factory not in names:raise TypeError('unregistered default factory')
        return ['default',names[v.default_factory],[[enc(k),enc(x)] for k,x in v.items()]]
    if isinstance(v,(Counter,OrderedDict,dict)):
        k='counter' if isinstance(v,Counter) else 'ordered' if isinstance(v,OrderedDict) else 'dict'
        return [k,[[enc(k),enc(x)] for k,x in v.items()]]
    if isinstance(v,(tuple,list)):return ['tuple' if isinstance(v,tuple) else 'list',[enc(x) for x in v]]
    if isinstance(v,(set,frozenset)):return ['frozen' if isinstance(v,frozenset) else 'set',sorted((enc(x) for x in v),key=lambda a:json.dumps(a,separators=(',',':')))]
    if isinstance(v,bytes):return ['bytes',v.hex()]
    return py.encode(v)
def dec(v):
    if isinstance(v,list):
        tag,*x=v
        if tag in ('dict','counter','ordered','proxy','default'):
            d=Counter() if tag=='counter' else OrderedDict() if tag=='ordered' else defaultdict({'none':None,'list':list,'set':set,'dict':dict,'int':int}[x[0]]) if tag=='default' else {}
            for k,a in x[-1]:
                k=dec(k)
                if k in d:raise ValueError('duplicate owner key')
                d[k]=dec(a)
            return MappingProxyType(d) if tag=='proxy' else d
        if tag in ('tuple','list','set','frozen'):
            return {'tuple':tuple,'list':list,'set':set,'frozen':frozenset}[tag](dec(a) for a in x[0])
        if tag=='bytes':return bytes.fromhex(x[0])
    return py.decode(v)
def line(v):return json.dumps(enc(v),separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()+b'\n'
def write(f,v):
    data=line(v)
    if len(data)>py.MAX_BYTES:raise ValueError('owner item over bound')
    f.write(data)
def read(f):
    b=f.readline(py.MAX_BYTES+1)
    if len(b)>py.MAX_BYTES or not b.endswith(b'\n'):raise ValueError('truncated owner stream')
    x=dec(json.loads(b))
    if line(x)!=b:raise ValueError('noncanonical downstream owner')
    return x

# Explicit state owners. Report-only counters and matured memory are included,
# not used as new trading inputs. Callback and immutable model object references stay bound.
F={
 'protector':('fills','count','rows','cache','current','error','errors','ep','entry'),
 'src':('errors','calls','checked','f','s','off','j','typ','x','i','geo','pre','seq','ep'),
 'hold_actual':('error','rows','count','last'),
 'hold_corrective':('error','rows','count','last'),
 'menus':('ids','first'),
 'r':('last','error','calls','counts','teacher_counts','masks','events','last_packet','label_rows','reference_coordinates','native_reads'),
 's':('counts','native_reads','last','source_events'),
 't':('records','trades','observations','lanes','error','last','coordinates'),
 'u':('obs','res','routes','native_bank_reads','error','last','lanes','requests_checked','ledger_obs','ledger_res','native_res','ledger_bank_reads','memory_obs','memory_mature','memory_rejected','memory_deliveries','memory_last','policy_obs','policy_mature','memory_res','policy_res','memory_bank_reads'),
 'n':('events','advisory','error','last','calls','ages','lanes','state_reads'),
 'b':('events','res','trades','routes','error','calls','last','prefix_checks','surface_events','surface_error','surface_state_reads'),
 'e':('events','trades','journal','last','error','routes','prefix_checks'),
 'rolling':('book_calls','book_reuse','windows','max_live','pending','next','stats','live_deliveries','live_lanes','source_kinds','bound_deliveries','last_cut','expiry','menu_cursor'),
 'early':('cursor','reused','live_records')
}
def objects(protector,hold,correct,menus,pipeline,streaming):
    return dict(protector=protector,src=protector.src,hold_actual=hold,hold_corrective=correct,menus=menus,
                **{k:getattr(pipeline,k) for k in ('r','s','t','u','n','b','e')},rolling=streaming,early=streaming.early)
def groups(obj,hold,correct,pipeline,protector):
    p=hold.prefix;assert p is correct.prefix
    g=hold._frozen_hft_group;assert g is correct._frozen_hft_group
    u=pipeline.u
    return dict(prefix=(p.n,p.path[:p.n],p.var[:p.n],p.start[:p.n]),
                shared_hft=(g['j'],g['packets']),src_q_rows=len(protector.src.q),
                release=[(c,e,a.errors,a.n_release,a.n_veto) for c,e,s,a in protector.release_states],
                streams={k:(v.t,v.cs) for k,v in u.memory_streams.items()},
                policy_streams={k:(v.t,v.cs) for k,v in u.policy_streams.items()})
def save(path,end,protector,hold,correct,menus,pipeline,streaming):
    obj=objects(protector,hold,correct,menus,pipeline,streaming)
    counts={}
    with Path(path).open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=1) as f:
        write(f,('TL_WU31_DOWNSTREAM1',end,len(F)))
        for k,names in F.items():
            o=obj[k];present=[n for n in names if hasattr(o,n)];write(f,(k,present))
            for n in present:
                v=getattr(o,n)
                # Per-item stream avoids a large historical JSON allocation.
                if type(v) is dict or isinstance(v,(Counter,OrderedDict,defaultdict)):
                    marker=enc(type(v)() if type(v) is not defaultdict else defaultdict(v.default_factory))
                    write(f,(n,'map',len(v)));write(f,dec(marker))
                    for a,b in v.items():write(f,(a,b))
                elif isinstance(v,list):
                    write(f,(n,'list',len(v)))
                    for a in v:write(f,a)
                else:write(f,(n,'value',v))
            counts[k]=len(present)
        g=groups(obj,hold,correct,pipeline,protector)
        write(f,len(g))
        for k,v in g.items():write(f,(k,v))
        write(f,'END')
    return counts
def load(path,end):
    out={};g={}
    with gzip.open(path,'rb') as f:
        if read(f)!=('TL_WU31_DOWNSTREAM1',end,len(F)):raise ValueError('downstream scope')
        for k,names in F.items():
            key,present=read(f)
            if key!=k or present!=[n for n in names if n in present]:raise ValueError('owner field scope')
            d={}
            for n in present:
                a,kind,v=read(f)
                if a!=n:raise ValueError('field order')
                if kind=='map':
                    if type(v)!=int or not 0<=v<=10000000:raise ValueError('map bound')
                    m=read(f)
                    if not isinstance(m,dict) or m:raise ValueError('map topology')
                    for _ in range(v):
                        k1,v1=read(f)
                        if k1 in m:raise ValueError('duplicate item')
                        m[k1]=v1
                    v=m
                elif kind=='list':
                    if type(v)!=int or not 0<=v<=10000000:raise ValueError('list bound')
                    v=[read(f) for _ in range(v)]
                elif kind!='value':raise ValueError('field type')
                d[n]=v
            out[k]=d
        n=read(f)
        if n!=6:raise ValueError('group shape')
        for _ in range(n):
            k,v=read(f)
            if k in g:raise ValueError('duplicate group')
            g[k]=v
        if read(f)!='END' or f.read(1):raise ValueError('owner suffix')
    return out,g
def restore(path,end,protector,hold,correct,menus,pipeline,streaming):
    out,g=load(path,end);obj=objects(protector,hold,correct,menus,pipeline,streaming)
    p=hold.prefix;n,*arrays=g['prefix']
    if not 0<=n<=end or any(len(x)!=n for x in arrays):raise ValueError('prefix frontier')
    if not 0<g['src_q_rows']<=end or len(g['release'])!=len(protector.release_states):raise ValueError('protection frontier')
    if set(g['streams'])!=set(pipeline.u.memory_streams) or set(g['policy_streams'])!=set(pipeline.u.policy_streams):raise ValueError('memory owner shape')
    # Pointer-backed entry/protection arrays must retain their native addresses.
    for k in ('ep','entry'):
        a,b=getattr(protector,k),out['protector'][k]
        if a.shape!=b.shape or a.dtype!=b.dtype:raise ValueError('native attached shape')
    for k,d in out.items():
        for a,v in d.items():
            if k=='protector' and a in ('ep','entry'):np.copyto(getattr(protector,a),v)
            elif k=='menus' and a=='ids':menus.ids[:]=v
            else:setattr(obj[k],a,v)
    p.n=n
    for a,v in zip(('path','var','start'),arrays):getattr(p,a)[:n]=v
    for h in (hold,correct):
        h.pre=None if h.last<0 else (p.path[:h.last+1],p.var[:h.last+1],p.start[:h.last+1])
    hg=hold._frozen_hft_group;hg['j'],hg['packets']=g['shared_hft']
    protector.src.q=protector.q[:g['src_q_rows']]
    for (c,e,s,a),(cc,ee,ae,nr,nv) in zip(protector.release_states,g['release']):
        c[:]=cc;e[:]=ee;a.errors[:]=ae;a.n_release=nr;a.n_veto=nv
    for key,owner in [('streams',pipeline.u.memory_streams),('policy_streams',pipeline.u.policy_streams)]:
        for k,(t,cs) in g[key].items():owner[k].t=t;owner[k].cs=cs
    return len(out)
def journal_digest(db):
    h=hashlib.sha256();counts={}
    for table,order in [('observed','trade,side,landmark'),('transfer4s','trade,side,event')]:
        n=0
        for r in db.execute(f'SELECT * FROM {table} ORDER BY {order}'):h.update(line(r));n+=1
        counts[table]=n
    return h.hexdigest(),counts
def journal_restore(path,pipeline):
    old=pipeline.r.journal;old.commit();want=journal_digest(old)
    tmp=Path(path).with_suffix('.tmp');tmp.unlink(missing_ok=True)
    with sqlite3.connect(tmp) as dst:old.backup(dst)
    os.replace(tmp,path);new=sqlite3.connect(path)
    try:
        if new.execute('PRAGMA quick_check').fetchone()!=('ok',) or journal_digest(new)!=want:raise RuntimeError('independent journal differs')
    except BaseException:new.close();raise
    # Use the original transient directory for continued writes. Saved checkpoint
    # remains immutable and the original shared journal alias is replaced.
    old.close();new.close()
    new=sqlite3.connect(str(Path(pipeline.r._temp.name)/'wu31_observed.sqlite'))
    try:
        with sqlite3.connect(f'file:{Path(path).resolve()}?mode=ro',uri=True) as src:src.backup(new)
        if journal_digest(new)!=want:raise RuntimeError('live journal differs')
    except BaseException:new.close();raise
    pipeline.r.journal=pipeline.s.journal=new
    return dict(sha256=want[0],rows=want[1])
