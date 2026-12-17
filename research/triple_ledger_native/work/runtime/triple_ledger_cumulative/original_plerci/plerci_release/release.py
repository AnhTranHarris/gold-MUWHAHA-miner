"""Paired release/veto branch atlas on unchanged chronological replay.
Training event selection is based on observed candidate role, never branch outcome.
"""
import os,sys,pathlib,ctypes as C
os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_release');sys.path.insert(0,str(D.parent/'plerci_episode'));import episode as e
np,pd,R=e.np,e.pd,e.R
S=C.CDLL(str(T/'stream_release.so'));S.stream.argtypes=e.S.stream.argtypes
for name in ['configure_chain','configure_capital','configure_cliff']:getattr(S,name).argtypes=getattr(e.S,name).argtypes
for name in ['cliff_actions','cliff_actual','cliff_correct','episode_blocks']:getattr(S,name).restype=C.c_int64
CB=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_double),C.c_int,C.c_int)
S.configure_release.argtypes=[C.c_int]*5+[C.c_void_p];S.release_rows.restype=C.c_int;S.release_data.restype=C.POINTER(C.c_double);S.release_changes.restype=C.c_int
RF=45;F=[f'x{i}' for i in range(RF)];LATS=[0,250,1000,-2]
class Replay(e.Replay):
 def __init__(self,m):super().__init__(m);S.configure_chain(np.load(R.D/f'chain_table_{m:02}.npz')['reserve'].ctypes.data)
 def run(self,lo,hi,lat,target=None,collect=0,callback=None,max_changes=1):
  ep=np.ascontiguousarray(self.ep[lo:hi]);S.configure_capital(ep.ctypes.data,self.xp.ctypes.data,1);model=self.model;S.configure_cliff(*( (model['nodes'].ctypes.data,model['roots'].ctypes.data,model['ends'].ctypes.data,6,0) if model is not None else (None,None,None,0,0)))
  cb=CB(callback) if callback is not None else None;S.configure_release(*(target if target else (-1,-1,-1)),collect,max_changes,C.cast(cb,C.c_void_p) if cb is not None else None)
  end=min(len(self.q),int(np.searchsorted(self.times,self.times[self.f[hi-1]]+31000,'right'))+1);old=R.S;R.S=S
  try:o,r=R.run_mixed(self.q,self.n,self.f,self.s,self.z,self.a,self.pred,13,lat,1,lo,hi,int(self.f[lo]),end,100)
  finally:R.S=old
  n=S.release_rows();v=np.ctypeslib.as_array(S.release_data(),shape=(n*(RF+3),)).copy().reshape(n,RF+3) if n else np.empty((0,RF+3));r.update(risk_reject=int((o[:,0]==4).sum()),cliff_actions=S.cliff_actions(),release_changes=S.release_changes(),cliff_actual=S.cliff_actual(),cliff_correct=S.cliff_correct());assert r['closed']+r['margin_reject']+r['capacity_reject']+r['risk_reject']==r['scheduled'];return o,r,v
 def outcome(self,o,r,maturity):
  j=min(len(self.q)-1,int(np.searchsorted(self.times,maturity,'right')-1));need=(self.q['a'][j]/50.+self.q['a'][j]-self.q['b'][j]+2)/100.;res=r['ending_balance']-need
  return dict(terminal_reserve=res,access=int(res>=0),restored=int(res>=float(self.a['gap_buffer'])),negative=int(r['net']<0),**r)
 def paired(self,lo,hi,lat,limit=4):
  b,br,v=self.run(lo,hi,lat,collect=1);sel=[]
  if len(v):
   # First accepted; first rejected for each role, and later-age rejected (selection from observed baseline, not labels).
   reject=v[:,2]==0;role=v[:,3+3]>0;age=v[:,3+1];mark=v[:,3+2];event=v[:,3+42]
   masks=[~reject,reject&role&(mark<0),reject&~role&(age>=3),reject&role&(age>=7),reject&(age>=14),reject]
   for mask in masks:
    for k in np.flatnonzero(mask):
     if k not in sel:sel.append(int(k));break
    if len(sel)>=limit:break
  rows=[]
  for k in sorted(sel):
   c=v[k];i,j,take=map(int,c[:3]);act=2 if take else 1;o,r,_=self.run(lo,hi,lat,(i,j,act));assert r['release_changes']==1
   done=(b[:,14]>0)&(b[:,1]<=j);other=(o[:,14]>0)&(o[:,1]<=j);assert np.array_equal(done,other) and np.array_equal(b[done],o[done]);admitted=self.f[lo:hi]<j;assert np.array_equal(o[admitted,0],b[admitted,0]);
   maturity=max(int(self.times[self.f[hi-1]]),int(b[b[:,14]>0,4].max()) if br['closed'] else 0,int(o[o[:,14]>0,4].max()) if r['closed'] else 0)
   B=self.outcome(b,br,maturity);A=self.outcome(o,r,maturity)
   rec=dict(month=self.m,start=lo,latency=lat,first_id=lo+i,ord=j,ms=int(self.times[j]),maturity=maturity,take=take,act=act,prefix=int(done.sum()),**dict(zip(F,c[3:])))
   for key in ['net','gross_loss','min_equity','access','restored','negative','late','closed','terminal_reserve']:
    rec['base_'+key]=B[key];rec['alt_'+key]=A[key];rec['d_'+key]=A[key]-B[key]
   rows.append(rec)
  return rows,dict(month=self.m,start=lo,latency=lat,events=len(v),paired=len(rows),base_net=br['net'],base_closed=br['closed'])
A=None;TM=None;M=None;LIMIT=4
def work(task):
 lo,lat=task;hi=int(np.searchsorted(TM,TM[lo]+120000,'left'))
 try:
  if hi<=lo or TM[hi-1]+31000>=A.times[-1]:return [],dict(month=M,start=lo,latency=lat,error='boundary')
  return A.paired(lo,hi,lat,LIMIT)
 except Exception as err:return [],dict(month=M,start=lo,latency=lat,error=repr(err))
def atlas(m,minutes=30):
 global A,TM,M
 from multiprocessing import get_context
 A=Replay(m);TM=A.times[A.f];M=m;bucket=TM//(minutes*60000);ss=np.r_[0,np.flatnonzero(bucket[1:]!=bucket[:-1])+1];tasks=[(int(lo),lat) for lo in ss for lat in LATS];path=D/f'contexts_{m:02}_{minutes}.csv';out=D/f'branches_{m:02}_{minutes}.csv';ctx=pd.read_csv(path).to_dict('records') if path.exists() else [];rows=pd.read_csv(out).to_dict('records') if out.exists() else [];done={(int(r['start']),int(r['latency'])) for r in ctx};tasks=[k for k in tasks if k not in done];tasks=tasks[:int(os.environ.get("MAX_TASKS","999999"))];print('PENDING',m,minutes,len(tasks),flush=True)
 with get_context('fork').Pool(3) as pool:
  for i,(rr,c) in enumerate(pool.imap(work,tasks,chunksize=8)):
   rows.extend(rr);ctx.append(c)
   if (i+1)%128==0:
    # write branches before context receipt; rerun dedup if interrupted between writes.
    save(out,rows);save(path,ctx);print(m,minutes,i+1,len(rows),flush=True)
 save(out,rows);save(path,ctx);print('COMPLETE',m,minutes,len(ctx),len(rows),flush=True)
def save(path,rows):
 if not rows:return
 df=pd.DataFrame(rows);keys=['month','start','latency']+(['ord','act'] if 'ord' in df else []);df=df.drop_duplicates(keys,keep='last');tmp=path.with_suffix('.tmp');df.to_csv(tmp,index=False);os.replace(tmp,path)
if __name__=='__main__':atlas(int(sys.argv[1]),int(sys.argv[2]))
