"""Authentic prior-only feature distillation queries, no outcomes or account trades.
Sample quote ordinals deterministically; compute exact inherited finite geometry.
"""
from pathlib import Path
import ctypes as C,hashlib,json,sys
import numpy as np
root=Path(sys.argv[1]).resolve();libpath=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve()
cut=1788220800000
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
lib=C.CDLL(str(libpath));scan=lib.aovl11_event_received;scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p];scan.restype=C.c_int
dtype=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);assert dtype.itemsize==16
raw=root.parent/'tl_range05_scratch/raw';jobs=[];parts={}
for month in range(1,9):
 p=raw/f'month{month:02}.bin';q=np.memmap(p,dtype,'r');assert np.all(q['t'][1:]>=q['t'][:-1]) and int(q['t'][-1])<cut
 rng=np.random.default_rng(461000+month)
 # Disjoint systematic stratified quote ordinal sample; no label-based selection.
 n=12000 if month<8 else 16000
 edges=np.linspace(1025,len(q),n+1,dtype='i8');idx=rng.integers(edges[:-1],edges[1:]);z=np.empty((n,136),'f4');g=np.empty(370,'f4')
 # Numpy searches sorted timestamps in contiguous temporary arrays; all geometry
 # pointed at an explicitly bounded received prefix, never future quotes.
 t=np.array(q['t']);beg=np.minimum(np.searchsorted(t,t[idx]-180000,side='right')-1,np.maximum(0,idx-1024));beg=np.maximum(0,beg)
 for j,(a,b) in enumerate(zip(beg,idx)):
  assert 0<=a<=b<len(q) and scan(q.ctypes.data+int(a)*16,int(b-a+1),g.ctypes.data)==1
  tr=g[:192].reshape(8,8,3);z[j,:128]=tr[:,:,:2].reshape(128)*3;z[j,128:]=tr[:,:,2].mean(1)*.7
 assert np.isfinite(z).all();parts[f'm{month}']=z
 jobs.append(dict(month=month,quotes=len(q),queries=n,first_ms=int(t[idx[0]]),last_ms=int(t[idx[-1]]),tape_sha256=sha(p),ordinal_sha256=hashlib.sha256(idx.tobytes()).hexdigest(),query_sha256=hashlib.sha256(z.tobytes()).hexdigest()))
 print(month,n,'norm',np.quantile((z*z).sum(1),[0,.5,1]),flush=True)
 del q,t
np.savez_compressed(out,**parts)
out.with_suffix('.json').write_text(json.dumps(dict(cutoff_ms=cut,scanner_sha256=sha(libpath),queries=jobs,labels_read=False,query_file_sha256=sha(out),scope='offline prior-only teacher queries; no runtime quote archive'),indent=2)+'\n')
