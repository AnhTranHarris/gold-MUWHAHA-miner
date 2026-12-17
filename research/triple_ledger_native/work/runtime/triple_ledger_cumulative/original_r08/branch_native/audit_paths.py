"""Independent reference for the current native now/wait labels.
Audit uses original February archived native observer states. No model fit.
"""
import numpy as np,ctypes as C,json,pathlib,zipfile,hashlib
from native_trail_bridge import DT
D=pathlib.Path(__file__).parent;W=D.parent
class OldContext(C.Structure):_fields_=[('x',C.c_float*40),('group',C.c_int),('side',C.c_int)]
class OldEpisode(C.Structure):
 _fields_=[(k,C.c_int) for k in ('i','f','s','group','anchor','end','units','mark','peak','minmark','giveback','net')]+[('time',C.c_int64),('ctx',OldContext),('request',C.c_int),('request_time',C.c_int64)]
parent=pathlib.Path('/mnt/data/HybridGate_R08_Integrated_Warm_Trajectory_Research_Checkpoint_20261130.zip')
with zipfile.ZipFile(parent) as z:e=np.frombuffer(z.read('native2/integrated_lanes/m02_100_0_whatif_lane1_v1_episodes.bin'),dtype=np.dtype(OldEpisode))
en=np.zeros(len(e),dtype=DT)
for k in e.dtype.names:en[k]=e[k]
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
raw=pathlib.Path('/tmp/hg_entryfix/raw/month02.bin');assert hashlib.file_digest(raw.open('rb'),'sha256').hexdigest()==json.loads((W/'quote_pins.json').read_text())[1]['sha256']
q=np.memmap(raw,Q,'r');ts=q['t'];lib=C.CDLL('/tmp/hg_r08_seq_audit.so')
lib.path_audit.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p];lib.path_audit.restype=None
def ref(e0,current,at,a):
 f,anchor,end,request,reqtime,side,net=map(int,[e0['f'],e0['anchor'],e0['end'],e0['request'],e0['request_time'],e0['s'],e0['net']])
 if at<anchor or at>=current:return None
 last=request if request>=0 else int(np.searchsorted(ts[:current],reqtime))
 if at>=last or at>=end:return (0.,0.,0.)
 field='a' if side else 'b'
 def cash(ix):return int(q['b'][f])-q['a'][ix]-2 if side else q['b'][ix]-int(q['a'][f])-2
 lo=int(np.searchsorted(ts[:at+1],int(ts[at])-1000));v=q[field][lo:at+1];spread=int(q['a'][at]-q['b'][at])
 scale=max(1,spread,int(np.ptp(v)));floor=int(cash(at))-max(spread,int(np.ceil(scale*a)),1)
 ix=np.arange(at+1,min(last,end+1));crossing=ix[cash(ix)<=floor]
 if not len(crossing):return (0.,0.,0.)
 hit=int(crossing[0]);fills=[max(hit+1,int(np.searchsorted(ts[:current],int(ts[hit])+l))) for l in [0,250,1000]]
 if any(v>=current or int(ts[v])-int(ts[f])>=30000 for v in fills):return None
 v=cash(np.array(fills));d=v-net
 return float(d.mean()),float((max(0,-net)-np.maximum(0,-v)).mean()),float(d.min())
rng=np.random.default_rng(81201);sidecounts=[0,0];valid=unknown=win=wait_better=equal=total=0
for idx in rng.choice(len(en),size=1200,replace=False):
 a=en[idx];current=min(len(q),int(np.searchsorted(ts,int(a['time'])+1000,'left'))+1)
 if current<=a['end'] or a['request_time']<0:continue
 later=max(int(a['anchor'])+1,int(np.searchsorted(ts[:current],int(ts[a['anchor']])+1000)))
 out=np.zeros((5,7));expected=np.zeros((5,7))
 for k,m in enumerate([.5,1,2,4,8]):
  n=ref(a,current,int(a['anchor']),m);l=ref(a,current,later,m)
  if later>=current and int(a['request_time'])<=int(ts[a['anchor']])+1000:l=(0.,0.,0.)
  if n is None or l is None:unknown+=1;continue
  valid+=1;expected[k]=[1,*n,*l]
  if n[0]>l[0]:win+=1
  elif n[0]<l[0]:wait_better+=1
  else:equal+=1
 lib.path_audit(q.ctypes.data,current,en[idx:idx+1].ctypes.data,out.ctypes.data)
 np.testing.assert_allclose(out,expected,rtol=0,atol=1e-10);sidecounts[int(a['s'])]+=1;total+=1
res=dict(episodes=total,BUY=sidecounts[0],SELL=sidecounts[1],paired_actions=valid,unknown=unknown,activate_now_higher_net=win,wait_higher_net=wait_better,equal_net=equal,native_numpy_exact=True)
print(res);(W/'path_audit_receipt.json').write_text(json.dumps(res,indent=2))
