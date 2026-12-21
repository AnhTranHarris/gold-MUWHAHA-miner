"""One native pair call for both distinct R46 banks. No historical recall in production."""
from pathlib import Path
import ctypes as C,hashlib,json,os,atexit
import numpy as np
D=Path(__file__).resolve().parent
FAMILY=9
P=C.c_void_p;I=C.c_int
ORDER=('a','ab','b','bb','o','ob','s')
SHAPES=((96,136),(96,),(48,96),(48,),(14,48),(14,),(14,136))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def load_nonanalog(root,mode,m):
 # All other V11 specialist weights are unchanged. Do not load frozen analog
 # archives (even transiently), nor unused calendar families.
 if m!=FAMILY:return None
 with np.load(root/f'model_{mode}_{m}.npz') as z:
  return {k:z[k] for k in z.files if not k.startswith('analog_')}
def adv(y):
 return .50*(y[:,1]-y[:,0])+.22*np.tanh(y[:,3]-y[:,2])+.16*(y[:,9]-y[:,6])+.07*np.tanh(y[:,10]-y[:,7])+.05*(y[:,13]-y[:,12])
def ref(q,v):
 x,y,d,temp=v;dist=np.maximum(0,(q*q).sum(1)[:,None]+d[None,:]-2*q@x.T)
 w=np.exp(-np.minimum(80,(dist-dist.min(1)[:,None])/temp)).astype('f4');z=w@y
 for a,b,n in [(0,6,14),(6,9,15),(9,12,16),(12,14,17)]:z[:,a:b]/=np.maximum(z[:,n,None],1e-12)
 return z[:,:14]
class CompactAnalog:
 compact=True
 def __init__(self,root):
  self.root=Path(root);self.audit=os.getenv('TL_FUSION_CHECK')=='1';self.w=[];self.ref=[];self.rows=[[],[]];self.routes=[[],[]];self.last=None;self.calls=0;self.queries=0;self.rejected=0;self.max_model_bytes=0
  self.lib=C.CDLL(str(D/'compact.so'));self.lib.tl_r46_count.argtypes=[];self.lib.tl_r46_count.restype=I;self.fn=self.lib.tl_r46_pair;self.fn.argtypes=[P,I,P,P,P];self.fn.restype=I
  receipt=json.loads((D/'training_receipt.json').read_text());assert receipt['causal_cutoff_ms']==1788220800000 and receipt['no_september_queries']
  for mode,r in enumerate(receipt['independent_modes']):
   assert r['mode']==mode and r['family']==FAMILY
   old=self.root/f'model_{mode}_{FAMILY}.npz';new=D/f'analog_mode{mode}_family{FAMILY}.npz'
   if sha(old)!=r['teacher_sha256'] or sha(new)!=r['artifact_sha256']:raise RuntimeError('R46 source/student hash mismatch')
   with np.load(new) as z:
    assert tuple(z[k].shape for k in ORDER)==SHAPES and all(z[k].dtype==np.float32 and np.isfinite(z[k]).all() for k in ORDER)
    w=np.ascontiguousarray(np.concatenate([z[k].ravel() for k in ORDER]),'f4')
   assert w.size==self.lib.tl_r46_count();w.setflags(write=False);self.w.append(w);self.max_model_bytes+=w.nbytes
   if self.audit:
    with np.load(old) as z:self.ref.append(tuple(z[k] for k in ('analog_x','analog_y','analog_norm','analog_temp')))
  atexit.register(self.report)
  print(f'R46_COMPACT_INIT family={FAMILY} modes=2 coefficient_bytes={self.max_model_bytes} reference_archives={len(self.ref)}',flush=True)
 def predict_pair(self,q,m):
  if m!=FAMILY:self.rejected+=1;raise RuntimeError(f'Compact R46 family {m} not authorized')
  if q.ndim!=2 or q.shape[1]!=136:raise ValueError('R46 coordinates')
  q=np.ascontiguousarray(q,'f4');out=np.empty((len(q),2,14),'f4')
  if not self.fn(q.ctypes.data,len(q),self.w[0].ctypes.data,self.w[1].ctypes.data,out.ctypes.data):raise RuntimeError('native R46 inference rejected')
  self.calls+=1;self.queries+=2*len(q)
  if self.audit:
   self.last=[]
   for mode in range(2):
    want=ref(q,self.ref[mode]);got=out[:,mode,:]
    self.rows[mode].append(np.column_stack((got,want)))
    self.last.append(want)
  return [(out[:,m,:6],out[:,m,6:12][:,[0,3,1,4,2,5]],out[:,m,12:14]) for m in (0,1)]
 def audit_route(self,mode,base,th,dirs,advantage,r,b,nd,gd,nn,aa,vv,gg,sc,cov,md,cons,newsc,win,cash,meta_coeff,func,meta):
  if not self.audit:return
  y=self.last[mode]
  an,aact,av,ad0=func['bundle'](y[:,:6],y[:,6:12][:,[0,3,1,4,2,5]],y[:,12:14])
  ds=np.column_stack([nd,gd,ad0]).astype('f4')
  mz=func['metafeat'](r,b,base,ds,nn,aa,vv,an,aact,av,gg)
  md0=meta.predict(mz,base,meta_coeff if meta_coeff.size else None)
  cons0=(.45*nd+.15*gd+.40*ad0).astype('f4')
  q=.65*nn+.35*an
  val=.48*np.clip(q[:,:2],0,1)+.32*np.clip(q[:,4:6],0,1)+.20*(.5+.5*np.tanh(q[:,2:4]))
  score0=(.92*sc+.08*val*(.8+.2*cov[:,None])).astype('f4')
  want=[func['flip'](base,v,th[2*k:2*k+2]) for k,v in enumerate((func['switch_score'](nd,base),func['switch_score'](gd,base),func['switch_score'](ad0,base),md0,func['switch_score'](cons0,base)))]
  assert np.array_equal(want[0],dirs[0]) and np.array_equal(want[1],dirs[1])
  self.routes[mode].append(np.column_stack((dirs[2],want[2],dirs[3],want[3],dirs[4],want[4],advantage,ad0,md-md0,cons-cons0,newsc-score0,win-np.clip(q[:,:2],0,1),cash-q[:,2:4])))
 def report(self):
  summary=dict(family=FAMILY,paired_calls=self.calls,independent_queries=self.queries,coefficient_bytes=self.max_model_bytes,raw_teacher_banks_loaded=len(self.ref),unauthorized=self.rejected,runtime_fit_calls=0,fused_static_calls=getattr(self,'fused_calls',0),fused_static_checks=getattr(self,'fused_checks',0),fused_static_max_abs=getattr(self,'fused_max_abs',0.),native_nonanalog_head_bytes=getattr(self,'native_head_bytes',0),duplicate_python_head_bytes_released=getattr(self,'released_head_bytes',0))
  if self.audit:
   summary['audit']=[]
   for mode in (0,1):
    if not self.rows[mode]:continue
    z=np.concatenate(self.rows[mode]);got,want=z[:,:14],z[:,14:];d=np.abs(got-want);a,b=adv(want),adv(got);strong=np.abs(a)>=.03;r=np.concatenate(self.routes[mode]);summary['audit'].append(dict(mode=mode,n=len(z),mae=d.mean(0).tolist(),p95=np.quantile(d,.95,axis=0).tolist(),max_abs=d.max(0).tolist(),adv_mae=float(np.abs(a-b).mean()),direction_agreement=float(np.mean((a>0)==(b>0))),strong_count=int(strong.sum()),strong_agreement=float(np.mean((a[strong]>0)==(b[strong]>0))) if strong.any() else None,r46_flip_agreement=float(np.mean(r[:,0]==r[:,1])),r46_flips_changed=int(np.sum(r[:,0]!=r[:,1])),r47_disagreement_flip_agreement=float(np.mean(r[:,2]==r[:,3])),r47_consensus_flip_agreement=float(np.mean(r[:,4]==r[:,5])),r47_meta_mae=float(np.abs(r[:,8]).mean()),consensus_mae=float(np.abs(r[:,9]).mean()),r48_score_mae=float(np.abs(r[:,10:12]).mean()),r48_score_max_abs=float(np.abs(r[:,10:12]).max()),r49_win_mae=float(np.abs(r[:,12:14]).mean()),r49_cash_mae=float(np.abs(r[:,14:16]).mean())))
  print('R46_COMPACT_RECEIPT',json.dumps(summary),flush=True)
