import os,sys,pathlib,ctypes as C
os.environ.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_episode');P=D.parent/'plerci_cliff';sys.path.insert(0,str(P));import run_ledger as L
R=L.R;np=L.np;pd=L.pd
S=C.CDLL(str(T/'stream_episode.so'));S.stream.argtypes=R.S.stream.argtypes;S.configure_chain.argtypes=[C.c_void_p];S.configure_capital.argtypes=[C.c_void_p,C.c_void_p,C.c_int];S.configure_cliff.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_int];S.cliff_actions.restype=C.c_int64;S.cliff_actual.restype=C.c_int64;S.cliff_correct.restype=C.c_int64;S.episode_blocks.restype=C.c_int64;R.S=S
LATS=[0,250,1000,-2];MODES=[0,5,6,7]
class Replay:
 def __init__(self,m):
  self.m=m; self.q,self.n,self.f,self.s,self.z,self.a,self.dates,self.times,self.cohorts=R.inputs(m);tab=np.load(R.D/f'chain_table_{m:02}.npz')['reserve'];S.configure_chain(tab.ctypes.data);p=np.load(R.T/f'forecast{m:02}.npz');self.pred=np.ascontiguousarray(np.column_stack([self.a['pred'][:,0],p['joint']]),'f4');self.ep=np.load(L.PT/f'pred_entry_{m:02}.npz')['pred'];self.xp=np.zeros((1,5),'f4');self.model=dict(np.load(P/f'model_{m:02}.npz')) if m>=4 else None
 def simulate(self,lo,hi,mode,lat):
  if mode and self.model is None:raise ValueError('No prior head')
  e=np.ascontiguousarray(self.ep[lo:hi]);S.configure_capital(e.ctypes.data,self.xp.ctypes.data,1)
  model=self.model;S.configure_cliff(None if mode==0 else model['nodes'].ctypes.data,None if mode==0 else model['roots'].ctypes.data,None if mode==0 else model['ends'].ctypes.data,mode,0)
  end=min(len(self.q),int(np.searchsorted(self.times,self.times[self.f[hi-1]]+31000,'right'))+1)
  o,r=R.run_mixed(self.q,self.n,self.f,self.s,self.z,self.a,self.pred,13,lat,1,lo,hi,int(self.f[lo]),end,100)
  r.update(risk_reject=int((o[:,0]==4).sum()),cliff_actions=S.cliff_actions(),cliff_actual=S.cliff_actual(),cliff_correct=S.cliff_correct(),episode_blocks=S.episode_blocks());assert r['closed']+r['margin_reject']+r['capacity_reject']+r['risk_reject']==r['scheduled'];return o,r
 def features(self,lo):
  j=max(0,int(self.f[lo])-1);t=self.times[j];q=self.q;mid=(int(q['a'][j])+int(q['b'][j]))*.005;sp=(int(q['a'][j])-int(q['b'][j]))*.01
  X=[mid,sp,100-(q['a'][j]/50.+q['a'][j]-q['b'][j]+2)/100.,np.sin(2*np.pi*(t%86400000)/86400000),np.cos(2*np.pi*(t%86400000)/86400000)]
  for w in [1000,3000,7000,30000,120000]:
   a=int(np.searchsorted(self.times,t-w,'left'));v=(q['a'][a:j+1].astype('f8')+q['b'][a:j+1])*.005;d=np.diff(v);dt=np.diff(self.times[a:j+1]);X.extend([len(v),v[-1]-v[0],np.ptp(v),np.abs(d).sum(),dt.max()/1000 if len(dt) else 0.,np.mean(q['a'][a:j+1]-q['b'][a:j+1])/100.])
  return np.array(X,'f4')
 def rolling(self):
  tm=self.times[self.f];bucket=tm//1800000;return np.r_[0,np.flatnonzero(bucket[1:]!=bucket[:-1])+1]

def save(path,rows):R.N.save_csv(path,pd.DataFrame(rows))
def roll(m):
 horizons=[int(v) for v in os.environ.get('HORIZONS','120000,300000').split(',')];path=D/f'episodes_{m:02}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(int(r['start']),int(r['horizon']),int(r['mode']),int(r['latency'])) for r in rows};a=Replay(m);tm=a.times[a.f];X=[];starts=a.rolling()
 for k0,lo in enumerate(starts):
  lo=int(lo);X.append(a.features(lo))
  if k0<int(os.environ.get("START_FROM","0")) or k0>=int(os.environ.get("START_TO","999999")):continue
  for h in horizons:
   hi=int(np.searchsorted(tm,tm[lo]+h,'left'))
   if tm[lo]+h+31000>=a.times[-1]:continue
   for lat in LATS:
    for mode in MODES:
     k=(lo,h,mode,lat)
     if k in done:continue
     try:
      o,r=a.simulate(lo,hi,mode,lat);u=o[:,14]>0;mature=max(int(tm[lo]+h),int(o[u,4].max()) if u.any() else int(tm[lo]+h));j=min(len(a.q)-1,int(np.searchsorted(a.times,mature,'right')-1));need=(a.q['a'][j]/50.+a.q['a'][j]-a.q['b'][j]+2)/100.;reserve=r['ending_balance']-need
      r.update(terminal_reserve=reserve,mature=mature,resolved=1,restored=int(reserve>=a.a['gap_buffer']),access=int(reserve>=0))
     except AssertionError as err:r=dict(resolved=0,mature=-1,error=str(err)[:200])
     rows.append(dict(month=m,start=lo,start_ms=int(tm[lo]),key=a.dates[lo],horizon=h,mode=mode,latency=lat,**r));done.add(k)
  if k0%64==0:save(path,rows)
 save(path,rows);np.savez_compressed(D/f'context_{m:02}.npz',start=starts,x=np.asarray(X));print('EPISODES',m,len(rows),flush=True)

def full(m,mode,periods):
 path=D/f'full_{m:02}_{mode}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['period'],r['key'],int(r['latency'])) for r in rows};a=Replay(m)
 for typ,lo,hi in a.cohorts:
  if typ not in periods:continue
  key=a.dates[lo]
  for lat in LATS:
   if (typ,key,lat) in done:continue
   o,r=a.simulate(lo,hi,mode,lat)
   if mode in (0,5) and typ=='day':
    base=pd.read_csv(P/f'{"control" if mode==0 else "adaptive_cash_guard"}_{m:02}.csv').set_index(['period','key','latency']).loc[(typ,key,lat)];assert abs(r['net']-base.net)<1e-5 and r['closed']==base.closed and abs(r['min_equity']-base.min_equity)<1e-5 and r['late']==base.late
   rows.append(dict(month=m,period=typ,key=key,mode=mode,latency=lat,**r));save(path,rows)
 print('FULL',m,mode,len(rows),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='roll':roll(int(sys.argv[2]))
 else:full(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4].split(','))
