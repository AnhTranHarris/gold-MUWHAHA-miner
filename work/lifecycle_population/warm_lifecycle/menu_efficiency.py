"""Exact storage/transport acceleration, enabled independently of decision logic."""
from bisect import bisect_left
from collections import Counter
import ast,ctypes as C,inspect,os,tempfile,textwrap,time,zipfile
from pathlib import Path
import numpy as np
STATS=Counter()
P=C.c_void_p;I=C.c_int

def mature_count(q,ids,first):
    boundary=int(np.searchsorted(q['t'],int(q['t'][-1])-26500,'left'))
    return bisect_left(ids,boundary,first)

def bounded_cadence(q,fills,events):
    # Original features observe 1/3/7/14s counts plus last-entry age, even
    # when the preceding fill is older than 14s. Retain that predecessor.
    start,stop=int(events.min()),int(events.max())
    boundary=int(np.searchsorted(q['t'],int(q['t'][start])-14000,'left'))
    hi=bisect_left(fills,stop)
    lo=bisect_left(fills,boundary,0,hi)
    if lo:lo-=1
    STATS['cadence_rows_avoided']+=len(fills)-(hi-lo)
    return np.asarray(fills[lo:hi],'i4')

def durable_npz(path,**arrays):
    # Same .npy bytes and ZIP codec; lower compression level, no new schema.
    # The file is fully committed before the native observer may retire rows.
    path=Path(path);start=time.perf_counter()
    fd,tmp=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
                for k,v in arrays.items():
                    with z.open(k+'.npy','w',force_zip64=True) as stream:
                        np.lib.format.write_array(stream,np.asanyarray(v),allow_pickle=False)
            f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(d)
        finally:os.close(d)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    STATS['menu_archive_bytes']+=path.stat().st_size
    STATS['menu_archive_files']+=1
    STATS['menu_archive_seconds']+=time.perf_counter()-start

def install(*,bounded_native=False,report_cache=False,batch_recipient=False):
    import menu_port as m
    from .rolling_delivery import RollingResearch
    # Use the original predictor body after its already-executed bind.
    old=m.protective_scores
    src=Path(old.__globals__['R'])/'protected_run_clean.py'
    node=next(n for n in ast.parse(src.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='protective_scores')
    i=next(i for i,n in enumerate(node.body) if isinstance(n,ast.Expr) and ast.unparse(n)=='a.bind(q, f, s)')
    del node.body[i]
    g=dict(old.__globals__);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(src),'exec'),g)
    predict=g['protective_scores']
    # Replace only the redundant copies and second bind in original method.
    wrapped=m.Menus.advance;orig=inspect.unwrap(wrapped);b=textwrap.dedent(inspect.getsource(orig))
    def rep(x,y):
        nonlocal b
        if b.count(x)!=1:raise ValueError((x,b.count(x)))
        b=b.replace(x,y)
    rep("q=self.q[:end];fills=np.array(self.ids,'i4');n=int(np.searchsorted(q['t'][fills],int(q['t'][-1])-26500,'left'))",
        "q=self.q[:end];n=mature_count(q,self.ids,self.first);STATS['historical_fill_copies_avoided']+=self.first")
    rep("f=np.repeat(fills[self.first:n],2)","f=np.repeat(np.asarray(self.ids[self.first:n],'i4'),2)")
    rep("src=self.protection.src;ff=np.asarray(self.protection.fills,'i4')\n src.bind(q,f,s)",
        "src=self.protection.src;src.bind(q,f,s);ff=bounded_cadence(q,self.protection.fills,src.j) if len(src.j) else np.empty(0,'i4')")
    # No prior chosen fills uses the original per-event cold branch; if all
    # chosen fills are later than the batch, keep the original batch predictor
    # and pass one later fill (zero cadence, original vectorized heads).
    rep("elif not len(ff):","elif not len(self.protection.fills):")
    rep("else:p=protective_scores(src,q,f,s,ff)",
        "else:\n  if not len(ff):ff=np.asarray(self.protection.fills[:1],'i4')\n  p=predict(src,q,f,s,ff);STATS['duplicate_protection_binds_avoided']+=1")
    rep("np.savez_compressed(", "durable_npz(")
    g=dict(orig.__globals__,mature_count=mature_count,bounded_cadence=bounded_cadence,predict=predict,durable_npz=durable_npz,STATS=STATS)
    exec(compile(b,'<bounded original menu preparation>','exec'),g);m.Menus.advance=g['advance']
    if wrapped is not orig:
        from .timing import wrap
        wrap(m.Menus,'advance')

    # Reuse native C ABI metadata and scratch per observer, not the immutable
    # delivered rows. ro() still makes independent retained snapshots.
    oldcap=RollingResearch.capture;b=textwrap.dedent(inspect.getsource(oldcap))
    rep("byid={};apis={}","byid={};apis={}\n    if not hasattr(self,'_native_scratch'):self._native_scratch=prepare(lib)\n    scratch=self._native_scratch")
    rep("count=api(lib,prefix+'_count',[P])(h);read=api(lib,prefix+'_read',[P,I,L,P,P]);peer=api(lib,prefix+'_recipient',[P,I,I,I,I,I,I,L,P,P]);m=np.empty(mw,'i8');v=np.empty(vw,'f8')",
        "count_fn,read,peer,m,v,pm,pv=scratch[family];count=count_fn(h)")
    rep("c=LifecycleConsumers(lib,h,self.q,None,None,book)\n    lm=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4')",
        "c,lm,hist,path,r1,hft,pl,hm,ha,hv,em,ev=scratch['lane'];c.h=h;c.book=book")
    rep("dst=self.receipts[key][family];pm=np.empty(mw+14,'i8');pv=np.empty(vw,'f8');peer=apis[family]",
        "dst=self.receipts[key][family];pm,pv=scratch[family][-2:];peer=apis[family]")
    rep("hft=api(lib,'hg_hft_menu_recipient',[P,I,I,I,I,I,I,I,L,P,P,P]);pl=api(lib,'hg_plerci_menu_recipient',[P,I,I,I,I,I,I,L,P,P])\n            mm=np.empty(26,'i8');aa=np.empty(71,'i4');vv=np.empty(213,'f4')",
        "mm,aa,vv=hm,ha,hv")
    rep("mm=np.empty(20,'i8');vv=np.empty(65,'f4');cursor=", "mm,vv=em,ev;cursor=")
    if os.getenv('TL_OBSERVER_SCHEDULE')=='1':
        from .observer_schedule import collect
        rep("for key in LANES:\n        for lane in range(c.count(h,*key)):\n            args=(h,*key,lane)\n            if not c.lane(*args,cut,ptr(lm),ptr(hist),ptr(path),ptr(r1)):continue",
            "for key,rows in collect(self,c,h,cut,LANES):\n        for lane,lm,hist,path,r1 in rows:\n            args=(h,*key,lane)")
    if report_cache:
        rep("ident,hist0,path0,r10=map(ro,(lm,hist,path,r1));anchor=int(ident[0])",
            "ident=ro(lm);history_packet=None;anchor=int(ident[0])")
        rep("if self.store is None:dst[dk]=Receipt",
            "if history_packet is None:\n                        history_packet=tuple(map(ro,(hist,path,r1)));STATS['retained_history_packets']+=1\n                    hist0,path0,r10=history_packet\n                    if self.store is None:dst[dk]=Receipt")
    if batch_recipient:
        from .recipient_batch import make as make_batch,verify as verify_batch
        rep("for row in byid[family].get(anchor,()):","selected=[]\n                for row in byid[family].get(anchor,()):")
        # Keep each original identity check, live dedup and disk check; only
        # collect distinct eligible records before the synchronous native batch.
        start=b.index("                    assert peer(*args,row.index,cut,ptr(pm),ptr(pv))")
        stop=b.index("                    if not checked:",start)
        b=b[:start]+'''                    selected.append(row)
                if selected:
                    if not hasattr(self,'_recipient_batch'):self._recipient_batch=make_batch(lib)
                    verify_batch(self._recipient_batch,h,key,lane,cut,ident,family,selected)
                for row in selected:
                    dk=(anchor,row.index)
'''+b[stop:]
    from types import SimpleNamespace
    def prepare(lib):
        G=oldcap.__globals__;api=G['api'];L=G['L'];SPECS=G['SPECS']
        result={}
        for family,(prefix,mw,vw,ready) in SPECS.items():
            result[family]=(api(lib,prefix+'_count',[P]),api(lib,prefix+'_read',[P,I,L,P,P]),api(lib,prefix+'_recipient',[P,I,I,I,I,I,I,L,P,P]),np.empty(mw,'i8'),np.empty(vw,'f8'),np.empty(mw+14,'i8'),np.empty(vw,'f8'))
        c=SimpleNamespace(count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]),lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]))
        result['lane']=(c,np.empty(14,'i8'),np.empty(300,'f8'),np.empty(24,'f8'),np.empty(134,'f4'),api(lib,'hg_hft_menu_recipient',[P,I,I,I,I,I,I,I,L,P,P,P]),api(lib,'hg_plerci_menu_recipient',[P,I,I,I,I,I,I,L,P,P]),np.empty(26,'i8'),np.empty(71,'i4'),np.empty(213,'f4'),np.empty(20,'i8'),np.empty(65,'f4'))
        STATS['observer_scratch_allocations']+=1
        return result
    g=dict(oldcap.__globals__,prepare=prepare,STATS=STATS)
    if batch_recipient:g.update(make_batch=make_batch,verify_batch=verify_batch)
    if os.getenv('TL_OBSERVER_SCHEDULE')=='1':g.update(collect=collect)
    exec(compile(b,'<resident original observer scratch>','exec'),g);capture=g['capture']
    if bounded_native:
        def retire(self,end):
            if self.store is None:raise RuntimeError('retirement requires durable disk evidence')
            capture(self,end)
            if end<=1:return
            lib=self.lib;expire=getattr(lib,'hg_forward_virtual_menu_expire');expire.argtypes=[P,I];expire.restype=I
            stat=getattr(lib,'hg_forward_virtual_menu_memory');stat.argtypes=[P,P];stat.restype=I
            # capture() commits SQLite even if no recipient lane is live.
            assert self.store.db.execute('SELECT max(ordinal) FROM frontiers').fetchone()[0]==end-1
            assert expire(self.h,end-1)
            a=np.empty(7,'i8');assert stat(self.h,a.ctypes.data)
            self.menu_memory=dict(zip(('published_anchors','retired_anchors','resident_rows','retired_rows','peak_rows','peak_vector_payload_bytes','resident_family_anchors'),map(int,a)))
            STATS['native_expiry_frontiers']+=1
        RollingResearch.capture=retire
    else:RollingResearch.capture=capture


def install_report_cache():
    """Bounded encoding cache, not a ledger or model cache.
    All key bytes are generated by the unchanged typed encoder. Non-int keys
    (including bool, numpy scalar and mixed tuples) fall back to original encode.
    No persisted payload, SQLite transaction or receipt checks are changed.
    """
    from functools import lru_cache
    from .report_spool import DiskMap,encode
    @lru_cache(maxsize=8192)
    def cached(key):return encode(key)
    def key_bytes(key):
        if type(key) is int or (type(key) is tuple and all(type(x) is int for x in key)):
            return cached(key)
        return encode(key)
    for name in ('__getitem__','__contains__','__setitem__','receipt_ref'):
        old=getattr(DiskMap,name);s=textwrap.dedent(inspect.getsource(old))
        assert s.count('encode(key)')==1
        s=s.replace('encode(key)','key_bytes(key)')
        g=dict(old.__globals__,key_bytes=key_bytes)
        exec(compile(s,'<bounded immutable report key bytes>','exec'),g)
        setattr(DiskMap,name,g[name])
    return cached
