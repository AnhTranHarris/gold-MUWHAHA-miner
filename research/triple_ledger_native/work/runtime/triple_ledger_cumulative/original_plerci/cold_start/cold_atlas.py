"""Prior-period branch corpus. No original caches or model files modified."""
import sys, pathlib, os
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'plerci_release'))
import widen as W
from release import Replay, R, S, np, pd, LATS
from multiprocessing import get_context
class February(Replay):
 def __init__(self):
  self.m=2; self.q,self.n,self.f,self.s,self.z,self.a,self.dates,self.times,self.cohorts=R.inputs(2)
  # No joint forecast or account-chain table for Feb. Retain residual model, disable new sequence authority.
  self.pred=np.ascontiguousarray(np.column_stack([self.a['pred'][:,0],np.zeros((len(self.a['pred']),5),'f4')]),'f4')
  self.ep=np.load('/tmp/plerci_capital/pred_entry_02.npz')['pred'];self.xp=np.zeros((1,5),'f4');self.model=None
  self.chain=np.full(108,1e9,'f4');S.configure_chain(self.chain.ctypes.data)
def run(m, minutes):
 W.A=February() if m==2 else Replay(m);W.TM=W.A.times[W.A.f];W.M=m
 tm=W.TM; b=tm//(minutes*60000);starts=np.r_[0,np.flatnonzero(b[1:]!=b[:-1])+1];tasks=[(int(lo),lat) for lo in starts for lat in LATS]
 out=D/f'blocks_{m:02}';out.mkdir(exist_ok=True)
 chunk=64; pending=[(i,tasks[i:i+chunk]) for i in range(0,len(tasks),chunk) if not (out/f'{i:05}.done').exists()]
 with get_context('fork').Pool(3) as pool:
  for offset,block in pending[:int(os.getenv('BLOCKS','99999'))]:
   results=pool.map(W.one,block,chunksize=4);rows=[v for rs,c in results for v in rs];ctx=[c for rs,c in results]
   errors=[c for c in ctx if 'error' in c and c['error']!="ValueError('boundary')"]
   if errors:raise RuntimeError(errors[:3])
   for name,values in [('branches',rows),('contexts',ctx)]:
    p=out/f'{offset:05}_{name}.csv';tmp=p.with_suffix('.tmp');pd.DataFrame(values).to_csv(tmp,index=False);os.replace(tmp,p)
   (out/f'{offset:05}.done').write_text(str(len(block))); print(m,offset,len(tasks),len(rows),flush=True)
 for name in ['branches','contexts']:
  frames=[]
  for p in sorted(out.glob(f'*_{name}.csv')):
   try:frames.append(pd.read_csv(p))
   except pd.errors.EmptyDataError:pass
  a=pd.concat(frames,ignore_index=True);a.to_csv(D/f'{name}_{m:02}.csv',index=False);print('CHECKPOINT',m,name,len(a),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]))
