"""Same inherited engine, quote-only source inputs, paired engine regression."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_FORWARD_DYNAMIC']='1'
import argparse,json,time,hashlib
from bridge import Packet,ROOT,HERE
import numpy as np
import test_native_forward_entry as live
ap=argparse.ArgumentParser();ap.add_argument('--month',type=int,default=2);ap.add_argument('--n',type=int,default=12000);ap.add_argument('--offset',type=int,default=3000000);ap.add_argument('--chunk',type=int,default=256);ap.add_argument('--variant',choices=['reference','native'],required=True);args=ap.parse_args()
tape=ROOT.parent/'tl_range05_scratch/raw'/f'month{args.month:02}.bin'
# The existing API opens a bounded quote tape. A small temporary file is a
# QC fixture, not replacement market data or a historical trade schedule.
q=np.memmap(tape,live.QT,'r',offset=args.offset*16,shape=(args.n,))
segment=HERE/f'qc_m{args.month:02}_{args.offset}_{args.n}.bin'
if not segment.exists():segment.write_bytes(q.tobytes())
assert segment.read_bytes()==q.tobytes()
p=Packet() if args.variant=='native' else None
old=live.callbacks
import inherited_dual_entry.forward_entry as fw
frames=[]
original_class=live.ForwardEntryBank
class CaptureForward(original_class):
 def receipt(self,*args,**kwargs):
  frames.append(self.frames[:self.count].copy())
  return super().receipt(*args,**kwargs)
live.ForwardEntryBank=CaptureForward
def callback_factory():
 ns=old()
 if p:p.install(ns)
 return ns
live.callbacks=callback_factory
start=time.perf_counter();r,a,rows=live.run(segment,args.n,args.chunk);secs=time.perf_counter()-start
r.update(native_adviser_calls=p.adviser_calls if p else 0,native_r99_calls=p.lib.native_r99_calls() if p else 0,native_r99_boundary_fallbacks=p.lib.native_r99_fallbacks() if p else 0,variant=args.variant,offset=args.offset,source_sha256=hashlib.sha256(q.tobytes()).hexdigest(),wall_s=secs,qps_including_startup=args.n/secs)
# Both original route and separate cooperative observer numerical/decision
# surfaces are recorded; the true nine-source raw mask is separate.
keys=('d','dt','t','raw_mask','mask','p','x','original_policy_out','branch','pre','y')
z={k:np.array([row[k] for row in rows]) for k in keys}
z.update({f'engine_{i}':e for i,e in enumerate(a)})
if frames:z['adviser_values']=frames[-1]['value'];z['adviser_valid']=frames[-1]['valid']
stem=HERE/f'm{args.month:02}_{args.offset}_{args.n}_{args.variant}'
np.savez_compressed(str(stem)+'.npz',**z);stem.with_suffix('.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2),flush=True)
