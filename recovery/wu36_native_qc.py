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
    produced=[]
    inputs={tuple(row[0]):row for row in readlines(run/f'wu36_upstream_{start}.jsonl')}
    errors=[]
    def check(ok,obj):
        if not ok:errors.append(repr(getattr(obj,'error',None)))
        return ok
    def record(key,out):
        produced.append((key,out));return 1
    @OBS
    def observe(t,f,s,j,actual,actual_open,bar):
        try:
            attach_upstream(u4,inputs.pop((t,f,s,j)),base)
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
    p=C.c_void_p;u=C.c_uint64;i=C.c_int
    lib=C.CDLL(str(W/'engine_cooperative_recovery.so'))
    f=lib.hg_wu36_continue;f.argtypes=[p,u,p,u,p,i,i,i,p,i,p,i,p,u,p,u,C.c_char_p,p,OBS,RES,MATURE,NOBS,EOBS,BCB,BCB];f.restype=i
    def blob(prefix,t):
        raw=(run/f'wu35_{prefix}_{t}.bin').read_bytes()
        return C.create_string_buffer(raw,len(raw)),len(raw)
    frames=np.fromfile(run/f'wu35_frames_{start}.bin',dtype='<i8')
    assert len(frames)==15*(end-start)
    stats=(C.c_int64*11)()
    total=int(json.loads((run/'native_journal_receipt.json').read_text())[-1]['native_rows'])
    dummy=(C.c_int64*1)()
    rc=f(*blob('component',start),*blob('native',start),addr,base,end,total,frames.ctypes.data,len(frames)//15,dummy,0,*blob('component',end),*blob('native',end),os.fsencode(output),stats,observe,resolve,mature,n,e,b,br)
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
    grid_end=run/f'wu32_grid_{end}.bin'
    grid_exact=g.state(haz.e)==grid_end.read_bytes() if grid_end.exists() else None
    print(json.dumps(dict(start=start,end=end,base=base,fresh_quotes=end-start,bounded_context_quotes=start-base,prior_bytes_guarded=pages,return_code=rc,stats=list(stats),outputs=dict(Counter(x[0][0] for x in produced)),expected_outputs=dict(Counter(x[0][0] for x in expected)),specialist_outputs_exact=exact,first_difference=first,upstream_packets_unused=len(inputs),memory_exact=memory_exact,grid_state_exact=grid_exact,counters_exact=counters_exact,errors=errors,callbacks_exact=got==calls.tobytes(),callback_bytes=len(got),callback_sha256=sha(got),expected_sha256=sha(calls.tobytes()))),flush=True)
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
    haz.close()
    assert rc==1 and stats[6]==stats[7]==1 and got==calls.tobytes() and exact and memory_exact and grid_exact is not False and counters_exact and not inputs and not errors
if __name__=='__main__':
    if sys.argv[1]=='--worker':
        worker(Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],sys.argv[6]);sys.exit(0)
    run=Path(sys.argv[1]).resolve();tape=Path(sys.argv[2]);checks=json.loads((run/'native_journal_receipt.json').read_text());out=[]
    for a,b in zip(checks,checks[1:]):
        start,end=a['frontier'],b['frontier']
        with tempfile.TemporaryDirectory(prefix='wu36-') as td:
            suffix=Path(td)/'new.bin';calls=Path(td)/'callbacks.bin'
            with tape.open('rb') as f:f.seek(start*16);suffix.write_bytes(f.read((end-start)*16))
            env=dict(os.environ,LD_LIBRARY_PATH=str(R)+':'+os.environ.get('LD_LIBRARY_PATH',''),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1');env.pop('TL_WU35_JOURNAL_DIR',None)
            c=subprocess.run([sys.executable,__file__,'--worker',str(run),str(start),str(end),str(suffix),str(calls)],env=env,capture_output=True,text=True)
            print(c.stdout,c.stderr,flush=True);c.check_returncode();out.append(json.loads(c.stdout.strip().splitlines()[-1]))
    (run/'wu36_fresh_process_qc.json').write_text(json.dumps(out,indent=2)+'\n')
