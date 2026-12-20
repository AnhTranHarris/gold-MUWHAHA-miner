"""One received quote sequence: live source publications + prior broad native clock.

Original runtime remains the execution authority. A compact bounded QC stream
is not a trade report or newly trained combined decision policy.
"""
import os,sys,time,argparse,json,ctypes as C
from pathlib import Path
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_FORWARD_DYNAMIC']='1'
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'tl_native_source_routes'))
from bridge import Packet,ROOT
import numpy as np
import test_native_forward_entry as live
from inherited_dual_entry import forward_entry as fw
ap=argparse.ArgumentParser()
ap.add_argument('--month',type=int,required=True);ap.add_argument('--offset',type=int,required=True);ap.add_argument('--n',type=int,required=True)
ap.add_argument('--chunk',type=int,default=256)
ap.add_argument('--tag',default='joined')
args=ap.parse_args()
raw=ROOT.parent/'tl_range05_scratch/raw'/f'month{args.month:02}.bin'
q=np.memmap(raw,live.QT,'r',offset=args.offset*16,shape=(args.n,))
stem=HERE/f'm{args.month:02}_{args.offset}_{args.n}_{args.tag}'
temp=stem.with_suffix('.bin');temp.write_bytes(q.tobytes())
P=C.c_void_p;I=C.c_int;L=C.c_int64
lib=C.CDLL(str(HERE/'source_plane.so'))
lib.plane_create.argtypes=[P,C.c_char_p,C.c_char_p];lib.plane_create.restype=P
for name in ("plane_receive","plane_advance"):
 f=getattr(lib,name);f.argtypes=[P,L];f.restype=I
lib.plane_publish.argtypes=[P,L,L,I,P,P,P,P,P];lib.plane_publish.restype=I
lib.plane_finish.argtypes=[P,L,P];lib.plane_finish.restype=I
lib.plane_free.argtypes=[P];lib.plane_free.restype=None
p=lib.plane_create(q.ctypes.data,os.fsencode(HERE/'projection.bin'),os.fsencode(stem));assert p
packet=Packet();old=live.callbacks;old_bind=live.bind;original=live.ForwardEntryBank;old_infer=fw.infer;frames=[];native_s=0.
class JoinedBank(original):
 def receive(self,k,j,d,t,state,out):
  global native_s
  ok=super().receive(k,j,d,t,state,out)
  if not ok:return ok
  row=self.v16.rows[-1]
  def a(x,dt):return np.ascontiguousarray(x,dtype=dt)
  masks=a(row['raw_mask'],'i4');parent=a(row['p'],'i4');policy=a(row['original_policy_out'],'i4')
  v=a(self.frames[k]['value'],'f4');valid=a(self.frames[k]['valid'],'u1')
  assert masks.size==2 and parent.size==2 and policy.size==32 and v.size==valid.size==336
  start=time.perf_counter()
  assert lib.plane_publish(p,d,t,self.month,*[z.ctypes.data for z in (masks,parent,policy,v,valid)])
  native_s+=time.perf_counter()-start
  return 1
 def receipt(self,*a,**kw):
  frames.append(self.frames[:self.count].copy())
  return super().receipt(*a,**kw)
def callbacks():
 ns=old();packet.install(ns);return ns
def bind(lib0,name,types,ret=I):
 f=old_bind(lib0,name,types,ret)
 if name!='hg_event_advance':return f
 def advance(handle,end):
  global native_s
  # The engine receives q[:end], evaluates prefill decisions up to end-2.
  assert lib.plane_receive(p,end)
  status=f(handle,end)
  if status:
   start=time.perf_counter();assert lib.plane_advance(p,end-1);native_s+=time.perf_counter()-start
  return status
 return advance
live.bind=bind;live.callbacks=callbacks;live.ForwardEntryBank=JoinedBank
try:
 start=time.perf_counter()
 result,engine,rows=live.run(temp,args.n,args.chunk)
 wall=time.perf_counter()-start
 # No publication beyond the actually received quote frontier.
 counters=np.zeros(6,'u8');start=time.perf_counter();assert lib.plane_finish(p,args.n,counters.ctypes.data);native_s+=time.perf_counter()-start
 result.update(dict(zip(('processed_quotes','broad_offers','source_offers','overlap','union_offers','prior_context_offers'),map(int,counters))))
 assert result['source_offers']==result['offers']
 assert result['union_offers']==result['source_offers']+result['broad_offers']-result['overlap']
 result.update(wall_s=wall,qps=args.n/wall,native_plane_s=native_s)
 z={k:np.array([row[k] for row in rows]) for k in ('d','dt','t','raw_mask','mask','p','x','original_policy_out','branch','pre','y')}
 z.update({f'engine_{i}':e for i,e in enumerate(engine)})
 z['adviser_values']=frames[-1]['value'];z['adviser_valid']=frames[-1]['valid']
 np.savez_compressed(str(stem)+'.npz',**z)
 stem.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:result[k] for k in ('processed_quotes','broad_offers','source_offers','overlap','union_offers','prior_context_offers','entries','wall_s','qps','native_plane_s')},indent=2),flush=True)
finally:
 lib.plane_free(p);live.bind=old_bind;live.callbacks=old;live.ForwardEntryBank=original;fw.infer=old_infer
 temp.unlink(missing_ok=True)
