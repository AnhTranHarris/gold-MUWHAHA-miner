"""Fork-based monthly action atlas: one read-only input set, independent native state per worker.
Atomic 256-context checkpoints. Does not rescan completed contexts. Windows reproduction can use serial action.py.
"""
from action import *
from multiprocessing import get_context
A=None; SCOPE=None; H=None; WIDE=None; TM=None; M=None

def one(kctx):
 k,lo,lat=kctx;a=A;tm=TM;h=H;wide=WIDE;context=dict(month=M,start=lo,latency=lat,scope=SCOPE,horizon=h)
 try:
  hi=int(np.searchsorted(tm,tm[lo]+120000,'left'))
  if SCOPE=='day':hi=next(hi for typ,l,hi in a.cohorts if typ=='day' and l==lo)
  if hi<=lo or tm[hi-1]+31000>=a.times[-1]:raise ValueError('boundary')
  o,r,v=a.branch(lo,hi,lat)
  if not len(v):return [dict(**context,resolved=1,active=0)]
  j=int(v[0,1]);hi=a.horizon_end(j,h)
  if hi<=lo or tm[hi-1]+31000>=a.times[-1]:raise ValueError('boundary after proposal')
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
  return block
 except (AssertionError,ValueError) as err:return [dict(**context,resolved=0,active=-1,error=str(err)[:200])]

def run(m,scope,h,wide):
 global A,SCOPE,H,WIDE,TM,M
 M=m;SCOPE=scope;H=h;WIDE=wide;A=Replay(m);TM=A.times[A.f]
 path=D/f'atlas_{m:02}_{scope}_{h}_{int(wide)}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(int(r['start']),int(r['latency'])) for r in rows}
 if scope=='archive':
  old=pd.read_csv(E/f'episodes_{m:02}.csv');u=old[(old['mode']==6)&(old['horizon']==120000)&(old['resolved']==1)&(old['cliff_actions']>0)];starts=list(zip(u.start.astype(int),u.latency.astype(int)))
 elif scope=='dense':
  b=TM//300000;ss=np.r_[0,np.flatnonzero(b[1:]!=b[:-1])+1];starts=[(int(lo),lat) for lo in ss for lat in LATS]
 elif scope=='dense_active':
  a=pd.read_csv(D/f'atlas_{m:02}_dense_120000_0.csv');u=a[(a.resolved==1)&(a.active==1)&(a.a0==0)];starts=list(zip(u.start.astype(int),u.latency.astype(int)))
 elif scope=='day':starts=[(lo,lat) for typ,lo,hi in A.cohorts if typ=='day' for lat in LATS]
 else:raise ValueError(scope)
 s=int(os.environ.get('START_FROM','0'));t=int(os.environ.get('START_TO',str(len(starts))));tasks=[(k,lo,lat) for k,(lo,lat) in enumerate(starts) if s<=k<t and (lo,lat) not in done]
 print('START',m,scope,h,wide,'pending',len(tasks),'total',len(starts),flush=True)
 with get_context('fork').Pool(3) as pool:
  for i,block in enumerate(pool.imap(one,tasks,chunksize=16)):
   rows.extend(block)
   if (i+1)%256==0:save(path,rows);print('DONE_BLOCK',i+1,len(tasks),flush=True)
 save(path,rows);print('COMPLETE',len(rows),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]),bool(int(sys.argv[4])))
