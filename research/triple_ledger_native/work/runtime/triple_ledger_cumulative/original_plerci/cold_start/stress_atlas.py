"""Controlled earlier-period reserve scenarios. Replay account policy with alternative starting capital, not hypothetical adjusted cash labels."""
from cold_atlas import *
import ctypes as C, inspect
import release as L
# Same branch metrics, but initial balance is the actual experimental starting balance.
exec(inspect.getsource(W.metrics).replace('def metrics(','def stress_metrics(').replace('cum=100+np.cumsum(cash)','cum=a.cap+np.cumsum(cash)'))
W.metrics=stress_metrics
class StressFebruary(February):
 def run(self,lo,hi,lat,target=None,collect=0,callback=None,max_changes=1):
  ep=np.ascontiguousarray(self.ep[lo:hi]);S.configure_capital(ep.ctypes.data,self.xp.ctypes.data,1);S.configure_cliff(None,None,None,0,0)
  cb=L.CB(callback) if callback is not None else None;S.configure_release(*(target if target else (-1,-1,-1)),collect,max_changes,C.cast(cb,C.c_void_p) if cb is not None else None)
  end=min(len(self.q),int(np.searchsorted(self.times,self.times[self.f[hi-1]]+31000,'right'))+1);old=R.S;R.S=S
  try:o,r=R.run_mixed(self.q,self.n,self.f,self.s,self.z,self.a,self.pred,13,lat,1,lo,hi,int(self.f[lo]),end,self.cap)
  finally:R.S=old
  n=S.release_rows();v=np.ctypeslib.as_array(S.release_data(),shape=(n*(L.RF+3),)).copy().reshape(n,L.RF+3) if n else np.empty((0,L.RF+3));r.update(risk_reject=int((o[:,0]==4).sum()),cliff_actions=S.cliff_actions(),release_changes=S.release_changes(),cliff_actual=S.cliff_actual(),cliff_correct=S.cliff_correct());assert r['closed']+r['margin_reject']+r['capacity_reject']+r['risk_reject']==r['scheduled'];return o,r,v

def work(task):
 lo,lat,res=task;a=W.A;j=max(0,int(a.f[lo])-1);need=(a.q['a'][j]/50.+a.q['a'][j]-a.q['b'][j]+2)/100.;a.cap=np.ceil((need+res)*100)/100.
 rows,c=W.one((lo,lat));c.update(start_reserve=res,start_capital=a.cap)
 for r in rows:r.update(start_reserve=res,start_capital=a.cap)
 return rows,c

def run():
 W.A=StressFebruary();W.TM=W.A.times[W.A.f];W.M=2;tm=W.TM;b=tm//3600000;starts=np.r_[0,np.flatnonzero(b[1:]!=b[:-1])+1];tasks=[(int(lo),lat,res) for lo in starts for lat in LATS for res in [.25,1.,2.]];out=D/'stress_blocks';out.mkdir(exist_ok=True);chunk=128;pending=[(i,tasks[i:i+chunk]) for i in range(0,len(tasks),chunk) if not (out/f'{i:05}.done').exists()]
 with get_context('fork').Pool(3) as pool:
  for offset,block in pending[:int(os.getenv('BLOCKS','99999'))]:
   results=pool.map(work,block,chunksize=4);rows=[v for rs,c in results for v in rs];ctx=[c for rs,c in results];errors=[c for c in ctx if 'error' in c and c['error']!="ValueError('boundary')"]
   if errors:raise RuntimeError(errors[:3])
   for name,values in [('branches',rows),('contexts',ctx)]:
    p=out/f'{offset:05}_{name}.csv';tmp=p.with_suffix('.tmp');pd.DataFrame(values).to_csv(tmp,index=False);os.replace(tmp,p)
   (out/f'{offset:05}.done').write_text(str(len(block)));print('STRESS',offset,len(tasks),len(rows),flush=True)
 for name in ['branches','contexts']:
  frames=[]
  for p in sorted(out.glob(f'*_{name}.csv')):
   try:frames.append(pd.read_csv(p))
   except pd.errors.EmptyDataError:pass
  a=pd.concat(frames,ignore_index=True);a.to_csv(D/f'stress_{name}.csv',index=False);print('CHECKPOINT',name,len(a),flush=True)
if __name__=='__main__':run()
