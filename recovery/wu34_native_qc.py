"""Fresh-process H06 event continuation; no full tape path in worker."""
import ctypes as C
import hashlib,json,mmap,os,struct,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
W=ROOT/'work/lifecycle_population/warm_lifecycle'
R=ROOT/'work/runtime/triple_ledger_cumulative'
def sha(b):return hashlib.sha256(b).hexdigest()
def worker(run,start,end,suffix,output):
    context=(run/f'wu34_context_{start}.bin').read_bytes()
    magic,n,base,k=struct.unpack_from('<8sQQQ',context);off=32+16*k
    assert magic==b'TL33CTX1' and n==start and 0<=base<start and len(context)-off==16*(start-base)
    fresh=Path(suffix).read_bytes();assert len(fresh)==16*(end-start)
    mm=mmap.mmap(-1,end*16);mm[base*16:start*16]=context[off:];mm[start*16:]=fresh
    addr=C.addressof(C.c_char.from_buffer(mm));pages=(base*16)//mmap.PAGESIZE*mmap.PAGESIZE
    if pages:
        protect=C.CDLL(None).mprotect;protect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];assert protect(addr,pages,0)==0
    p=C.c_void_p;u=C.c_uint64;i=C.c_int
    lib=C.CDLL(str(W/'engine_native_reconstruct.so'))
    f=lib.hg_wu34_continue;f.argtypes=[p,u,p,u,p,i,i,i,p,i,p,i,p,u,p,u,C.c_char_p,p];f.restype=i
    def blob(prefix,t):
        raw=(run/f'wu34_{prefix}_{t}.bin').read_bytes()
        return C.create_string_buffer(raw,len(raw)),len(raw)
    frames=np.fromfile(run/f'wu34_frames_{start}.bin',dtype='<i8');calls=np.fromfile(run/f'wu34_calls_{start}.bin',dtype='<i8')
    assert len(frames)==15*(end-start)
    stats=(C.c_int64*11)()
    total=int(json.loads((run/'native_reconstruct_receipt.json').read_text())[-1]['native_rows'])
    rc=f(*blob('component',start),*blob('native',start),addr,base,end,total,frames.ctypes.data,len(frames)//15,calls.ctypes.data,len(calls),*blob('component',end),*blob('native',end),os.fsencode(output),stats)
    got=Path(output).read_bytes() if Path(output).exists() else b''
    print(json.dumps(dict(start=start,end=end,base=base,fresh_quotes=end-start,bounded_context_quotes=start-base,prior_bytes_guarded=pages,return_code=rc,stats=list(stats),callback_bytes=len(got),callbacks_exact=got==calls.tobytes(),callback_sha256=sha(got),expected_sha256=sha(calls.tobytes()))),flush=True)
    assert rc==1 and stats[6]==stats[7]==1 and got==calls.tobytes()
if __name__=='__main__':
    if sys.argv[1]=='--worker':
        worker(Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],sys.argv[6]);sys.exit(0)
    run=Path(sys.argv[1]).resolve();tape=Path(sys.argv[2]);checks=json.loads((run/'native_reconstruct_receipt.json').read_text());out=[]
    for a,b in zip(checks,checks[1:]):
        start,end=a['frontier'],b['frontier']
        with tempfile.TemporaryDirectory(prefix='wu34-') as td:
            suffix=Path(td)/'new.bin';calls=Path(td)/'callbacks.bin'
            with tape.open('rb') as f:f.seek(start*16);suffix.write_bytes(f.read((end-start)*16))
            env=dict(os.environ,LD_LIBRARY_PATH=str(R)+':'+os.environ.get('LD_LIBRARY_PATH',''))
            c=subprocess.run([sys.executable,__file__,'--worker',str(run),str(start),str(end),str(suffix),str(calls)],env=env,capture_output=True,text=True)
            print(c.stdout,c.stderr,flush=True);c.check_returncode();out.append(json.loads(c.stdout.strip().splitlines()[-1]))
    (run/'wu34_fresh_process_qc.json').write_text(json.dumps(out,indent=2)+'\n')
