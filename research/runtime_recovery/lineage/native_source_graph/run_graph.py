"""Forward original source producer connected to the native paired recipient.

No loaded offer archive, no future outcome fields. The C++ consumer receives
source packets in decision order and a received-prefix watermark each chunk.
Python orchestration here is the original reference producer, not the native
lifecycle throughput benchmark.
"""
import os,sys,argparse,subprocess,struct,time,json
from pathlib import Path
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_FORWARD_DYNAMIC']='1'
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'tl_native_source_routes'))
from bridge import ROOT,Packet
from bridge_graph import Graph
import numpy as np
import test_native_forward_entry as live
ap=argparse.ArgumentParser()
ap.add_argument('--offset',type=int,default=5015135);ap.add_argument('--n',type=int,default=8000);ap.add_argument('--chunk',type=int,default=317);ap.add_argument('--tag',default='graph8k');ap.add_argument('--check',action='store_true')
a=ap.parse_args()
q=np.memmap(ROOT.parent/'tl_range05_scratch/raw/month09.bin',live.QT,'r',offset=a.offset*16,shape=(a.n,))
temp=here/(a.tag+'.input.bin');temp.write_bytes(q.tobytes())
proc=subprocess.Popen([str(here.parent/'native_trailing/run.sh'),str(ROOT),str(a.offset),str(a.n),str(here/a.tag),'4096','1','1'],stdin=subprocess.PIPE,bufsize=65536)
def send(d,side,t,frame=None):
 proc.stdin.write(struct.pack('<iiq16f',d,side,t,*([0.]*16 if frame is None else frame)))
old=live.callbacks;old_bind=live.bind;original=live.ForwardEntryBank
sys.path.insert(0,str(here.parent/'source_receipt_owner'))
from qc_stream import SourceQCStream
if os.getenv('TL_OPERATIONAL_REPLAY')=='1':
 sys.path.insert(0,str(here.parent/'operational_retirement'))
 from source_operational import OperationalQC as SourceQCStream
packet=Packet();graph=Graph(a.check);w=SourceQCStream(here/(a.tag+'.source_qc.npy'));frontier=1;setup=0.;advance_time=0.
class SourceBank(original):
 def receive(self,k,j,d,t,state,out):
  ok=super().receive(k,j,d,t,state,out)
  if not ok:return ok
  r=self.v16.rows[-1]
  assert r['d']==d and r['dt']==t and j==d+1 and j<frontier
  # Original R99 unified mode 1 uses policy index 0, 7 reservation states,
  # two directional heads. The score tuple exactly matches entry_assembly.py.
  selected=int(r['original_policy_out'][28]);frame=np.r_[r['x'][762:776],r['p'][1],selected].astype('f4')
  send(d,selected,t,frame);w.append((d,selected,*map(float,frame)))
  return 1
def callbacks():
 global setup
 start=time.perf_counter()
 saved={k:os.environ[k] for k in ('ENABLE_V9','ENABLE_V17','ENABLE_V18','ENABLE_V19','ENABLE_V20','ENABLE_V21')}
 if not a.check:
  for k in saved:os.environ[k]='0'
 try:ns=old()
 finally:os.environ.update(saved)
 packet.install(ns);graph.install(ns);setup=time.perf_counter()-start
 return ns
def bind(lib,name,types,ret=live.I):
 f=old_bind(lib,name,types,ret)
 if name!='hg_event_advance':return f
 def advance(h,end):
  global frontier,advance_time
  frontier=end
  start=time.perf_counter();status=f(h,end);advance_time+=time.perf_counter()-start
  if status:send(-2,-1,end-1);proc.stdin.flush()
  return status
 return advance
live.callbacks=callbacks;live.bind=bind;live.ForwardEntryBank=SourceBank
begin=time.perf_counter()
try:
 result,engine,rows=live.run(temp,a.n,a.chunk)
 # Month 9 authenticated current-adviser binding must not silently fall back
 # to the expensive original Python bank. Earlier unsupported families fail
 # through the catalog before this point.
 if result['month']>1 and not a.check:
  assert packet.adviser_calls==result['offers'],('native adviser delivery incomplete',packet.adviser_calls,result['offers'])
 print('SOURCE_NATIVE_ADVISER_DELIVERY',packet.adviser_calls,result['offers'],flush=True)
 send(-3,-1,a.n);proc.stdin.flush();proc.stdin.close()
 assert proc.wait()==0
 w.finish()
 p=json.loads((here/(a.tag+'.paired.json')).read_text())
 assert p['source_rows']==len(w)==result['offers']
 assert p['source_selected']==w.selected==p['qualified_offers']
 result.update(wall_s=time.perf_counter()-begin,paired=p,source_stream=True,source_input_archive=False,graph=graph.receipt(),callback_initialization_s=setup,advance_s=advance_time,advance_qps=a.n/advance_time)
 (here/(a.tag+'.source.json')).write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(dict(offers=len(w),selected=p['source_selected'],wall_s=result['wall_s'],paired=p),indent=2))
finally:
 w.close()
 if proc.poll() is None:proc.kill();proc.wait()
 temp.unlink(missing_ok=True)
