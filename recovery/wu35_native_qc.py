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
    # The original base 4U consumer sees a contiguous causal local prefix.
    # No recorded 4U response is supplied to native continuation.
    from warm_lifecycle.contract_recovery import fresh_consumer,digest
    from h06r4u_event_connection import OBS,RES
    begin=json.loads((run/f'wu35_contract_{start}.json').read_text())
    assert begin['frontier']==start
    qt=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
    q=np.frombuffer(context[off:]+fresh,dtype=qt)
    u4=fresh_consumer(q,begin['month'],base,start,begin['pending'])
    produced=[];resolved=[]
    @OBS
    def observe(t,f,s,j,actual,actual_open,bar):
        if not u4.observe(t,f-base,s,j-base,actual,actual_open,bar):return 0
        produced.append(dict(trade=t,side=s,fill=f,event=j,sha256=digest(u4.obs[t,s])))
        return 1
    @RES
    def resolve(t,f,s,j,now,req):
        if not u4.resolve(t,f-base,s,j-base,now-base,req):return 0
        resolved.append((t,s,j,now));return 1
    p=C.c_void_p;u=C.c_uint64;i=C.c_int
    lib=C.CDLL(str(W/'engine_native_journal.so'))
    f=lib.hg_wu35_continue;f.argtypes=[p,u,p,u,p,i,i,i,p,i,p,i,p,u,p,u,C.c_char_p,p,OBS,RES];f.restype=i
    def blob(prefix,t):
        raw=(run/f'wu35_{prefix}_{t}.bin').read_bytes()
        return C.create_string_buffer(raw,len(raw)),len(raw)
    frames=np.fromfile(run/f'wu35_frames_{start}.bin',dtype='<i8')
    assert len(frames)==15*(end-start)
    stats=(C.c_int64*11)()
    total=int(json.loads((run/'native_journal_receipt.json').read_text())[-1]['native_rows'])
    dummy=(C.c_int64*1)()
    rc=f(*blob('component',start),*blob('native',start),addr,base,end,total,frames.ctypes.data,len(frames)//15,dummy,0,*blob('component',end),*blob('native',end),os.fsencode(output),stats,observe,resolve)
    # Comparison data is read only after all fresh computation returns.
    wanted=json.loads((run/f'wu35_contract_{end}.json').read_text())
    expected=[a for a in wanted['observations'] if start<=a['event']<end]
    forecasts_exact=sorted(produced,key=lambda a:(a['trade'],a['side']))==sorted(expected,key=lambda a:(a['trade'],a['side']))
    calls=np.fromfile(run/f'wu35_calls_{start}.bin',dtype='<i8')
    got=Path(output).read_bytes() if Path(output).exists() else b''
    print(json.dumps(dict(start=start,end=end,base=base,fresh_quotes=end-start,bounded_context_quotes=start-base,prior_bytes_guarded=pages,return_code=rc,stats=list(stats),original_4u_observations=len(produced),original_4u_resolutions=len(resolved),original_4u_forecasts_exact=forecasts_exact,original_4u_error=u4.error,recorded_4u_responses_supplied=False,callback_bytes=len(got),callbacks_exact=got==calls.tobytes(),callback_sha256=sha(got),expected_sha256=sha(calls.tobytes()))),flush=True)
    assert rc==1 and stats[6]==stats[7]==1 and got==calls.tobytes() and forecasts_exact and not u4.error
if __name__=='__main__':
    if sys.argv[1]=='--worker':
        worker(Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],sys.argv[6]);sys.exit(0)
    run=Path(sys.argv[1]).resolve();tape=Path(sys.argv[2]);checks=json.loads((run/'native_journal_receipt.json').read_text());out=[]
    for a,b in zip(checks,checks[1:]):
        start,end=a['frontier'],b['frontier']
        with tempfile.TemporaryDirectory(prefix='wu35-') as td:
            suffix=Path(td)/'new.bin';calls=Path(td)/'callbacks.bin'
            with tape.open('rb') as f:f.seek(start*16);suffix.write_bytes(f.read((end-start)*16))
            env=dict(os.environ,LD_LIBRARY_PATH=str(R)+':'+os.environ.get('LD_LIBRARY_PATH',''),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1');env.pop('TL_WU35_JOURNAL_DIR',None)
            c=subprocess.run([sys.executable,__file__,'--worker',str(run),str(start),str(end),str(suffix),str(calls)],env=env,capture_output=True,text=True)
            print(c.stdout,c.stderr,flush=True);c.check_returncode();out.append(json.loads(c.stdout.strip().splitlines()[-1]))
    (run/'wu35_fresh_process_qc.json').write_text(json.dumps(out,indent=2)+'\n')
