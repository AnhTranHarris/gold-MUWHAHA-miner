"""Fresh-process H06 event continuation; no full tape path in worker."""
import ctypes as C
import hashlib,json,mmap,os,struct,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
W=ROOT/'work/lifecycle_population/warm_lifecycle'
R=ROOT/'work/runtime/triple_ledger_cumulative'
sys.path.insert(0,str(R));sys.path.insert(0,str(ROOT/'work/lifecycle_population'))
def sha(b):return hashlib.sha256(b).hexdigest()
def worker(run,start,end,suffix,output):
    context=(run/f'wu35_context_{start}.bin').read_bytes()
    magic,n,base,k=struct.unpack_from('<8sQQQ',context);off=32+16*k
    assert magic==b'TL33CTX1' and n==start and 0<=base<start and len(context)-off==16*(start-base)
    fresh=Path(suffix).read_bytes();assert len(fresh)==16*(end-start)
    mm=mmap.mmap(-1,end*16);mm[base*16:start*16]=context[off:];mm[start*16:]=fresh
    addr=C.addressof(C.c_char.from_buffer(mm));pages=(base*16)//mmap.PAGESIZE*mmap.PAGESIZE
    if pages:
        protect=C.CDLL(None).mprotect;protect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];assert protect(addr,pages,0)==0
    from warm_lifecycle.cooperative_recovery import (fresh as make_fresh,load,readlines,attach_upstream,contract_obs,contract_res,mature_out,hazard_obs,hazard_res,n_obs,atlas_obs,memory_snapshot,digest)
    from h06r4u_event_connection import OBS,RES
    from h06r4w_event_connection import MATURE
    from h06r4n_event_connection import OBS as NOBS
    from h06r4e_event_connection import CB as EOBS
    from h06r4b_event_connection import CB as BCB
    begin=load(run/f'wu36_cooperative_{start}.json')
    assert begin['frontier']==start and begin['base']==base
    qt=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
    q=np.frombuffer(context[off:]+fresh,dtype=qt)
    u4,haz,land,atlas=make_fresh(q,begin['month'],base,start,begin)
    # Reattach the exact incremental 4B scanner, including floating-point
    # prefix accumulators, instead of rebuilding a numerically different grid.
    from warm_lifecycle.scanner_checkpoint import grid_abi
    from warm_lifecycle.observer_context import replace_method
    import h06r4b_event_connection as hb
    g=grid_abi();haz.close();haz.e=g.restore((run/f'wu32_grid_{start}.bin').read_bytes())
    assert haz.e and base<=g.stats(haz.e)['next']<=start
    from types import SimpleNamespace
    def scan(h,fi,side,ji,x,o,gr):
        nxt=g.stats(h)['next'];end0=ji+base+1
        assert base<=nxt<=end0<=end
        part=q[nxt-base:end0-base]
        return g.suffix(h,part.ctypes.data,len(part),fi+base,side,ji+base,x,o,gr)
    hb.OBS_GRID=SimpleNamespace(observed_grid=scan,destroy=g.free)
    # The original full-prefix physical scanner is not available in this
    # worker. Every independently emitted forecast is compared with its
    # integrated parent after execution instead of importing recorded outputs.
    replace_method(hb.HazardEvent,'observe',[("   e=grid.make(ptr(self.q),j+1)\n   try:xx,oo,gg,*_=grid_scan(e,[f],[s],[j-f],False)\n   finally:grid.destroy(e)\n   np.testing.assert_array_equal(x,xx);np.testing.assert_array_equal(o,oo);np.testing.assert_array_equal(g,gg);self.prefix_checks+=x.size+o.size+g.size","   self.prefix_checks+=x.size+o.size+g.size")],{})
    from warm_lifecycle.upstream_recovery import (restored,offer_received,rpacket,tpacket,digest as upstream_digest)
    from warm_lifecycle.scanner_checkpoint import abi as r61abi
    from h06r4r_event_consumer import CALLBACK as ROBS
    from h06r4t_event_connection import CB as TFILL
    from warm_lifecycle.cooperative_recovery import load as load_state
    initial=load_state(run/f'wu37_owner_{start}.json')
    if 'r_order' not in initial:initial.update(load_state(run/f'wu37_recipient_order_{start}.json'))
    projections=load_state(run/f'wu37_projection_{start}.json')
    r99,r61,v16,v12,r4,s4,t4=restored(q,initial,projections,base,start)
    u4.r99=r99;u4.trace=t4
    codec=r61abi();t4.scan.close();scan=codec.restore((run/f'wu32_r61_{start}.bin').read_bytes())
    assert scan and base<=codec.stats(scan)['next']<=start
    class Scan:
        def observed(self,raw,fill):
            n=codec.stats(scan)['next'];f=fill+base
            assert base<=n<=f<=end
            part=q[n-base:f-base]
            dc=np.empty((1,2,80),'f4');x=np.empty((1,60),'f4');g=np.empty(1,'i4')
            assert codec.suffix(scan,part.ctypes.data,len(part),f,dc.ctypes.data,x.ctypes.data,g.ctypes.data)
            return dc,x,g
        def close(self):pass
    t4.scan=Scan()
    provided={int(row[0]['d'])+1:row for row in readlines(run/f'wu37_offers_{start}.jsonl')}
    generated=[]
    produced=[]

    errors=[]
    def check(ok,obj):
        if not ok:errors.append(repr(getattr(obj,'error',None)))
        return ok
    def record(key,out):
        produced.append((key,out));return 1
    @OBS
    def observe(t,f,s,j,actual,actual_open,bar):
        try:
            if not check(u4.observe(t,f-base,s,j-base,actual,actual_open,bar),u4):return 0
            return record(('uobs',t,s,j),contract_obs(u4,t,s,base))
        except Exception as ex:errors.append(repr(ex));return 0
    @RES
    def resolve(t,f,s,j,now,req):
        if not check(u4.resolve(t,f-base,s,j-base,now-base,req),u4):return 0
        return record(('ures',t,s,now),contract_res(u4,t,s,base))
    @MATURE
    def mature(t,f,b,s,j,req,ptr):
        v=np.ctypeslib.as_array(ptr,shape=(36,)).copy()
        for idx in (1,8,10):
            if v[idx]>=0:v[idx]-=base
        prev=u4.memory_rejected.copy()
        if not check(u4.mature(t,f-base,b,s,j-base,req-base if req>=0 else req,v.ctypes.data_as(C.POINTER(C.c_int64))),u4):return 0
        return record(('mature',t,b,s,j),mature_out(u4,t,b,s,prev,base))
    @NOBS
    def n(t,f,a,j,m,o):
        if not check(land.observe(t,f-base,a,j-base,m,o),land):return 0
        return record(('nobs',t,j,m),n_obs(land,t,m,base))
    @BCB
    def b(t,f,s,j,a,o,flags,hi,lo):
        if not check(haz.observe(t,f-base,s,j-base,a,o,flags,hi,lo),haz):return 0
        return record(('bobs',t,s,j),hazard_obs(haz,t,s,j-base,base))
    @BCB
    def br(t,f,s,j,a,tr,se,typ,cash):
        if not check(haz.resolve(t,f-base,s,j-base,a,tr-base,se-base,typ,cash),haz):return 0
        return record(('bres',t,s,j,a,se),hazard_res(haz,t,s,j-base,a,base))
    @EOBS
    def e(t,f,s,j,*rest):
        if not check(atlas.observe(t,f-base,s,j-base,*rest),atlas):return 0
        return record(('eobs',t,s,j,rest[2]),atlas_obs(atlas,t,s,rest[2],base))
    @ROBS
    def r(t,f,s,j,m,o):
        try:
            if not check(r4._callback(t,f-base,s,j-base,m,o),r4):return 0
            generated.append((('r4r',t,j),rpacket(r4,s4,t,j-base,base)));return 1
        except Exception as ex:errors.append(repr(ex));return 0
    @TFILL
    def t(t,f,s):
        try:
            if not check(t4._fill(t,f-base,s),t4):return 0
            generated.append((('r4t',t,f),tpacket(t4,t,f-base,base)));return 1
        except Exception as ex:errors.append(repr(ex));return 0
    OFFER=C.CFUNCTYPE(C.c_int,C.c_int)
    @OFFER
    def offer(j):
        try:
            if j not in provided:return 1
            packet=provided.pop(j)
            local=offer_received(r99,r61,v16,v12,packet,base);assert local==j-base
            generated.append((('r99',j),upstream_digest(r99.rows.get(local),base)));return 1
        except Exception as ex:errors.append(repr(ex));return 0
    p=C.c_void_p;u=C.c_uint64;i=C.c_int
    lib=C.CDLL(str(W/'engine_upstream_recovery.so'))
    f=lib.hg_wu37_continue;f.argtypes=[p,u,p,u,p,i,i,i,p,i,p,i,p,u,p,u,C.c_char_p,p,OBS,RES,MATURE,NOBS,EOBS,BCB,BCB,ROBS,TFILL,OFFER];f.restype=i
    def blob(prefix,t):
        raw=(run/f'wu35_{prefix}_{t}.bin').read_bytes()
        return C.create_string_buffer(raw,len(raw)),len(raw)
    frames=np.fromfile(run/f'wu35_frames_{start}.bin',dtype='<i8')
    assert len(frames)==15*(end-start)
    stats=(C.c_int64*11)()
    total=int(json.loads((run/'native_journal_receipt.json').read_text())[-1]['native_rows'])
    dummy=(C.c_int64*1)()
    rc=f(*blob('component',start),*blob('native',start),addr,base,end,total,frames.ctypes.data,len(frames)//15,dummy,0,*blob('component',end),*blob('native',end),os.fsencode(output),stats,observe,resolve,mature,n,e,b,br,r,t,offer)
    # Read comparison output only after independent computation.
    wanted=load(run/f'wu36_cooperative_{end}.json')
    expected=list(readlines(run/f'wu36_events_{start}.jsonl'))
    calls=np.fromfile(run/f'wu35_calls_{start}.bin',dtype='<i8')
    got=Path(output).read_bytes() if Path(output).exists() else b''
    first=next(((i,x,y) for i,(x,y) in enumerate(zip(produced,expected)) if x!=y),None)
    from collections import Counter
    mem=memory_snapshot(u4,int(q['t'][-1]))
    memory_exact=digest(mem)==digest(wanted['streams'])
    counters_exact=(u4.memory_rejected==wanted['memory_rejected'] and u4.memory_deliveries==wanted['memory_deliveries'] and u4.requests_checked==wanted['requests_checked'])
    exact=produced==expected
    # Suffix reference forecasts are comparison-only, never supplied during execution.
    exp_up=list(readlines(run/f'wu37_packets_{start}.jsonl'))
    up_exact=generated==exp_up
    up_diff=next(((i,x,y) for i,(x,y) in enumerate(zip(generated,exp_up)) if x!=y),None)
    scan_end=run/f'wu32_r61_{end}.bin'
    scanner_exact=codec.state(scan)==scan_end.read_bytes() if scan_end.exists() else None
    upstream_end=load_state(run/f'wu37_owner_{end}.json')
    slots_exact=np.array_equal(r99.slots,upstream_end['slots']) and all(np.array_equal(getattr(v16,k),upstream_end['v16'][k]) for k in ('slots','fixed','pc'))
    # No full-prefix or projected suffix packet supplied to this worker.

    grid_end=run/f'wu32_grid_{end}.bin'
    grid_exact=g.state(haz.e)==grid_end.read_bytes() if grid_end.exists() else None
    print(json.dumps(dict(start=start,end=end,base=base,fresh_quotes=end-start,bounded_context_quotes=start-base,prior_bytes_guarded=pages,return_code=rc,stats=list(stats),outputs=dict(Counter(x[0][0] for x in produced)),expected_outputs=dict(Counter(x[0][0] for x in expected)),specialist_outputs_exact=exact,first_difference=first,offer_packets_unused=len(provided),upstream_outputs=dict(Counter(x[0][0] for x in generated)),expected_upstream_outputs=dict(Counter(x[0][0] for x in exp_up)),upstream_outputs_exact=up_exact,first_upstream_difference=up_diff,r61_scanner_exact=scanner_exact,router_slots_exact=slots_exact,recorded_suffix_projections_supplied=False,memory_exact=memory_exact,grid_state_exact=grid_exact,counters_exact=counters_exact,errors=errors,callbacks_exact=got==calls.tobytes(),callback_bytes=len(got),callback_sha256=sha(got),expected_sha256=sha(calls.tobytes()))),flush=True)
    if not exact:
        print('DIFFERENCE_COUNTS',dict(Counter(x[0][0] for x,y in zip(produced,expected) if x!=y)),flush=True)
        owner=run/f'wu31_downstream_{end}.gz'
        if owner.exists() and first and first[1][0][0]=='bobs':
            from warm_lifecycle.downstream_owner_checkpoint import load as owner_load
            full,_=owner_load(owner,end)
            _,t,s,j=first[1][0];k=(t,s,j);l=(t,s,j-base)
            old=full['b']['events'][k];new=haz.events[l]
            print('B_FIELDS',[(name,digest(new[name],base),digest(old[name])) for name in old if digest({name:new[name]},base)!=digest({name:old[name]})],flush=True)
            print('B_SURFACE',digest(haz.surface_events[l]),digest(full['b']['surface_events'][k]),flush=True)
            for name in old:
                if name not in ('fill','event') and digest(new[name])!=digest(old[name]):
                    print('FIELD',name,repr(new[name])[:500],repr(old[name])[:500],flush=True)
    if not up_exact and (run/f'wu31_downstream_{end}.gz').exists():
        from warm_lifecycle.downstream_owner_checkpoint import load as owner_load
        from warm_lifecycle.upstream_recovery import canonical
        full,_=owner_load(run/f'wu31_downstream_{end}.gz',end)
        for name,parent,child in [('R',full['r']['last_packet'],r4.last_packet),('S',full['s']['last'],s4.last)]:
            for key,val in child.items():
                if val is None:continue
                expect=parent.get(key)
                if expect is None or val['event']+base!=expect['event']:continue
                different=[k for k in val if upstream_digest({k:val[k]},base)!=upstream_digest({k:expect[k]})]
                if different:
                    print('DIFF_FIELDS',name,key, different,flush=True)
                    for k in different:
                        if k=='reference':
                            print('REF_SUB',[(x,upstream_digest(val[k][x]),upstream_digest(expect[k][x])) for x in val[k]],flush=True)
                            for mode in val[k]['modes']:
                                c0=val[k]['modes'][mode];c1=expect[k]['modes'][mode]
                                for sub in c0:
                                    if upstream_digest(c0[sub])!=upstream_digest(c1[sub]):
                                        if isinstance(c0[sub],np.ndarray):
                                            print('REF_DELTA',mode,sub,np.max(np.abs(c0[sub]-c1[sub])),np.flatnonzero(c0[sub].ravel()!=c1[sub].ravel())[:30].tolist(),flush=True)
                                        else:print('REF_DELTA',mode,sub,repr(c0[sub]),repr(c1[sub]),flush=True)
                        elif k=='basis':
                            print('BASIS_DELTA',np.max(np.abs(val[k]-expect[k])),flush=True)
                        else:print('DIFF',k,repr(val[k])[:100],repr(expect[k])[:100],flush=True)
                    break
    haz.close();r4.close();codec.free(scan)
    assert rc==1 and stats[6]==stats[7]==1 and got==calls.tobytes() and exact and memory_exact and grid_exact is not False and counters_exact and up_exact and scanner_exact is not False and slots_exact and not provided and not errors
if __name__=='__main__':
    if sys.argv[1]=='--worker':
        worker(Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],sys.argv[6]);sys.exit(0)
    run=Path(sys.argv[1]).resolve();tape=Path(sys.argv[2]);checks=json.loads((run/'native_journal_receipt.json').read_text());out=[]
    for a,b in zip(checks,checks[1:]):
        start,end=a['frontier'],b['frontier']
        with tempfile.TemporaryDirectory(prefix='wu37-') as td:
            suffix=Path(td)/'new.bin';calls=Path(td)/'callbacks.bin'
            with tape.open('rb') as f:f.seek(start*16);suffix.write_bytes(f.read((end-start)*16))
            env=dict(os.environ,LD_LIBRARY_PATH=str(R)+':'+os.environ.get('LD_LIBRARY_PATH',''),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1');env.pop('TL_WU35_JOURNAL_DIR',None)
            c=subprocess.run([sys.executable,__file__,'--worker',str(run),str(start),str(end),str(suffix),str(calls)],env=env,capture_output=True,text=True)
            print(c.stdout,c.stderr,flush=True);c.check_returncode();out.append(json.loads(c.stdout.strip().splitlines()[-1]))
    (run/'wu37_fresh_process_qc.json').write_text(json.dumps(out,indent=2)+'\n')
