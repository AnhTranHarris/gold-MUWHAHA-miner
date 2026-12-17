"""Actual-proposal-conditioned paired account rollouts, original quote engine reused.
A0 accept, A1 defer discretionary protection 1000ms, A2 reject discretionary protection for this position.
Only first two distinct positions with eligible proposals may branch. No new entries are manufactured.
"""
import os,sys,pathlib,ctypes as C
os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_action');E=D.parent/'plerci_episode';sys.path.insert(0,str(E))
import episode as e
np,pd,R,L=e.np,e.pd,e.R,e.L
S=C.CDLL(str(T/'stream_action.so'))
S.stream.argtypes=e.S.stream.argtypes
for name in ['configure_chain','configure_capital','configure_cliff']:getattr(S,name).argtypes=getattr(e.S,name).argtypes
for name in ['cliff_actions','cliff_actual','cliff_correct','episode_blocks']:getattr(S,name).restype=C.c_int64
CB=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_double),C.c_int,C.c_int)
S.configure_action.argtypes=[C.c_int,C.c_int,C.c_void_p];S.action_rows.restype=C.c_int;S.action_data.restype=C.POINTER(C.c_double)
AF=41;LATS=[0,250,1000,-2];FEATURES=[f'x{i}' for i in range(AF)]
class Replay(e.Replay):
 def __init__(self,m):super().__init__(m);S.configure_chain(np.load(R.D/f'chain_table_{m:02}.npz')['reserve'].ctypes.data)
 def branch(self,lo,hi,lat,a0=0,a1=0,callback=None):
  ep=np.ascontiguousarray(self.ep[lo:hi]);S.configure_capital(ep.ctypes.data,self.xp.ctypes.data,1);model=self.model;S.configure_cliff(model['nodes'].ctypes.data,model['roots'].ctypes.data,model['ends'].ctypes.data,6,0);cb=CB(callback) if callback is not None else None;S.configure_action(a0,a1,C.cast(cb,C.c_void_p) if cb is not None else None)
  end=min(len(self.q),int(np.searchsorted(self.times,self.times[self.f[hi-1]]+31000,'right'))+1);old=R.S;R.S=S
  try:o,r=R.run_mixed(self.q,self.n,self.f,self.s,self.z,self.a,self.pred,13,lat,1,lo,hi,int(self.f[lo]),end,100)
  finally:R.S=old
  n=S.action_rows();v=np.ctypeslib.as_array(S.action_data(),shape=(n*(AF+4),)).copy().reshape(n,AF+4) if n else np.empty((0,AF+4));r.update(risk_reject=int((o[:,0]==4).sum()),cliff_actions=S.cliff_actions(),cliff_actual=S.cliff_actual(),cliff_correct=S.cliff_correct(),episode_blocks=S.episode_blocks());assert r['closed']+r['margin_reject']+r['capacity_reject']+r['risk_reject']==r['scheduled'];return o,r,v
 def horizon_end(self,j,h):return min(len(self.f),int(np.searchsorted(self.times[self.f],self.times[j]+h,'left')))
 def prefixcheck(self,o,b,lo,j):
  # All fills before the proposal are identical; all admissions before proposal remain identical.
  done=(b[:,14]>0)&(b[:,1]<=j);other=(o[:,14]>0)&(o[:,1]<=j);assert np.array_equal(done,other) and np.array_equal(o[done],b[done]);admitted=self.f[lo:lo+len(o)]<j;assert np.array_equal(o[admitted,0],b[admitted,0]);return int(done.sum())
 def outcome(self,o,r,maturity):
  j=min(len(self.q)-1,int(np.searchsorted(self.times,maturity,'right')-1));need=(self.q['a'][j]/50.+self.q['a'][j]-self.q['b'][j]+2)/100.;res=r['ending_balance']-need
  return dict(terminal_reserve=res,access=int(res>=0),restored=int(res>=float(self.a['gap_buffer'])),negative=int(r['net']<0),**r)
def save(path,rows):e.save(path,rows)
def atlas(m,scope='archive',h=120000,wide=False):
 a=Replay(m);path=D/f'atlas_{m:02}_{scope}_{h}_{int(wide)}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(int(r['start']),int(r['latency'])) for r in rows};tm=a.times[a.f]
 if scope=='archive':
  old=pd.read_csv(E/f'episodes_{m:02}.csv');u=old[(old['mode']==6)&(old['horizon']==120000)&(old['resolved']==1)&(old['cliff_actions']>0)];starts=list(zip(u.start.astype(int),u.latency.astype(int)))
 elif scope=='dense':
  # New 5-minute starting blocks; no use of their future outcomes to select a starting point.
  bucket=tm//300000;starts0=np.r_[0,np.flatnonzero(bucket[1:]!=bucket[:-1])+1];starts=[(int(lo),lat) for lo in starts0 for lat in LATS]
 elif scope=='day':starts=[(lo,lat) for typ,lo,hi in a.cohorts if typ=='day' for lat in LATS]
 else:raise ValueError(scope)
 # Bounded, deterministic blocks, with atomic checkpoint after every 64 contexts.
 starti=int(os.environ.get('START_FROM','0'));endi=int(os.environ.get('START_TO','999999999'))
 for k,(lo,lat) in enumerate(starts):
  if k<starti or k>=endi or (lo,lat) in done:continue
  hi=int(np.searchsorted(tm,tm[lo]+120000,'left'))
  if scope=='day':hi=next(hi for typ,l,hi in a.cohorts if typ=='day' and l==lo)
  context=dict(month=m,start=lo,latency=lat,scope=scope,horizon=h)
  try:
   if hi<=lo or tm[hi-1]+31000>=a.times[-1]:raise ValueError('boundary')
   o,r,v=a.branch(lo,hi,lat)
   if not len(v):rows.append(dict(**context,resolved=1,active=0));done.add((lo,lat));continue
   j=int(v[0,1]);hi=a.horizon_end(j,h)
   if hi<=lo or tm[hi-1]+31000>=a.times[-1]:raise ValueError('boundary after proposal')
   # Require the same exact proposal in a new, extended admission window.
   b,br,bv=a.branch(lo,hi,lat);assert np.array_equal(v[0],bv[0]);branches={(0,0):(b,br,bv)}
   for a0 in (0,1,2):
    if a0:branches[a0,0]=a.branch(lo,hi,lat,a0,0)
    if wide and len(branches[a0,0][2])>=2:
     for a1 in (1,2):branches[a0,a1]=a.branch(lo,hi,lat,a0,a1)
   maturity=max(int(a.times[j]+h),max(int(o[o[:,14]>0,4].max()) if (o[:,14]>0).any() else 0 for o,_,_ in branches.values()))
   block=[]
   for (a0,a1),(o,r,v) in branches.items():
    assert np.array_equal(bv[0,:3],v[0,:3]) and np.array_equal(bv[0,4:],v[0,4:]);pc=a.prefixcheck(o,b,lo,j)
    if a1:
     pb,_,pv=branches[a0,0];assert np.array_equal(pv[1,:3],v[1,:3]) and np.array_equal(pv[1,4:],v[1,4:]);pc+=a.prefixcheck(o,pb,lo,int(pv[1,1]))
    r=a.outcome(o,r,maturity);rec=dict(**context,resolved=1,active=1,first_ord=j,first_id=lo+int(v[0,0]),first_ms=int(a.times[j]),maturity=maturity,a0=a0,a1=a1,second=int(len(v)>1),prefix_checks=pc,**r)
    rec.update(dict(zip(FEATURES,v[0,4:])));rec.update({f'z{i}':v[1,i+4] for i in range(AF)} if len(v)>1 else {});block.append(rec)
   rows.extend(block);done.add((lo,lat))
  except (AssertionError,ValueError) as err:rows.append(dict(**context,resolved=0,active=-1,error=str(err)[:200]));done.add((lo,lat))
  finally:
   if k%64==0:save(path,rows);print('BLOCK',m,scope,h,k,len(rows),flush=True)
 save(path,rows);print('ATLAS',m,scope,h,len(rows),flush=True)
if __name__=='__main__':atlas(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]),bool(int(sys.argv[4])))
