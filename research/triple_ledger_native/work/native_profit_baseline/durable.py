"""All chronological offer evidence, compressed atomic shards; replay verifies
committed prefix. This is NOT an engine-state snapshot. Batch C++ only replaces
the Python transport loop and calls every original exported reader."""
from pathlib import Path
import os,ctypes as C,numpy as np
from shard import Shards,digest,atomic_json,KEYS
from inherited_dual_entry.route_handoff import FRAME
D=Path(__file__).resolve().parent;P=C.c_void_p;I=C.c_int;L=C.c_int64
lib=C.CDLL(str(D/'evidence_gather.so'));f=lib.collect_evidence;f.argtypes=[P,I,L]+[P]*15;f.restype=I
class Durable(Shards):
 def __init__(self,out,identity):
  super().__init__(out,identity,limit=256);self.last=0;self.ready_count=0;self.maturity_path=self.out/'maturity.bin';self.pending=self.out/'maturity.bin.pending';self.sink=self.pending.open('wb')
  self.old=self.maturity_path.open('rb') if self.maturity_path.exists() else None;self.oldsize=self.maturity_path.stat().st_size if self.old else 0
 def capture(self,joint,k,d,t,state,original,dual,row,result,port):
  geo=np.empty(264,'f4');clock=np.empty(80,'i8');raw=np.empty(1,FRAME);p=np.empty((3,3,2,3,4),'f8');moments=np.empty((6,2,2,3,3,55),'f8');cal=np.empty((6,3,2,2,3,3,9),'f8');lm=np.empty(4,'i8');lx=np.empty(1208,'f4');ly=np.empty(26,'f8')
  functions=[C.cast(getattr(joint.lib,n),P) for n in ('hg3_joint_entry_context','hg3_routes_publication','hg3_read_publication','hg3_read_pair','hg3_read_calibration','hg3_ln_source_frame')]
  ret=f(joint.h,k,d,*functions,*(a.ctypes.data for a in (geo,clock,raw,p,moments,cal,lm,lx,ly)))
  if ret!=1:raise RuntimeError(f'original evidence reader error {ret} at {k}')
  assert np.all(p[...,3][p[...,0]>0]<d) and np.all(moments[...,9][moments[...,0]>0]<d) and np.all(cal[...,8][cal[...,0]>0]<d)
  assert k==self.count and lm[2]==d
  record=(np.array([k,d,t,state,original,dual,result],'i8'),geo,clock,raw['value'][0],raw['valid'][0],p,moments,cal,row['x'],row['raw_mask'],lx,ly,row['p'],row['pre'],row['branch'],row['original_policy_out'],row['mask'])
  self.buf.append(tuple(np.array(a,copy=True) for a in record));self.count+=1
  target=self.manifest['shards'][self.i]['count'] if self.i<len(self.manifest['shards']) else self.limit
  if len(self.buf)>=target:self.flush()
  rows=port.latest_records[self.ready_count:];a=np.array([(*r['identity'],r['fill'],r['exit'],r['ready'],r['cash']) for r in rows],'i8').reshape(-1,7)
  if len(a):
   if self.old and self.sink.tell()<self.oldsize:
    count=min(a.nbytes,self.oldsize-self.sink.tell());assert self.old.read(count)==a.tobytes()[:count]
   a.tofile(self.sink);self.ready_count+=len(a)
 def progress(self,j,total):
  self.last=j
  # During restart do not flush an incomplete already-committed shard.
  if self.i>=len(self.manifest['shards']):self.flush()
  self.sink.flush();os.fsync(self.sink.fileno())
  # New work-unit boundary is committed only after exact previous replay.
  if self.i>=len(self.manifest['shards']) and self.sink.tell()>=self.oldsize:
   atomic_json(self.out/'progress.json',dict(received=j,required=total,offers=self.count,maturity_records=self.ready_count,all_quotes_received=j==total,complete=False))
 def close(self):
  self.sink.flush();os.fsync(self.sink.fileno());n=self.sink.tell();self.sink.close()
  if self.old:self.old.close()
  if n>=self.oldsize and self.i>=len(self.manifest['shards']):os.replace(self.pending,self.maturity_path)
