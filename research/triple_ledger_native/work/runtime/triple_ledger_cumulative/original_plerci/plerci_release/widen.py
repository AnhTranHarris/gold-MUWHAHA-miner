"""Second cycle: 30-minute starting blocks, five-minute admission horizon and realized capital-chain outcomes.
Branch comparison at a common clock; every alternative is a complete independent account simulation.
"""
from release import *
from multiprocessing import get_context
A=None;TM=None;M=None;HORIZON=300000

def metrics(a,o,r,lo,hi,i,maturity):
 z=a.outcome(o,r,maturity);u=np.flatnonzero(o[:,14]>0);u=u[np.lexsort((u,o[u,1]))];assert o[i,14]>0;ord0=int(o[i,1]);p=int(np.flatnonzero(u==i)[0]);# parent closure plus first three subsequent closures; reserve after all closes at same quote
 cash=o[u,5]/100.;j=o[u,1];cum=100+np.cumsum(cash);need=(a.q['a'][j]/50.+a.q['a'][j]-a.q['b'][j]+2)/100.;res=cum-need;end_same=np.searchsorted(j,j,'right')-1;res=cum[end_same]-need;after=res[p:min(p+4,len(u))];parent_res=float(res[p]);next3=cash[p+1:p+4];later=a.f[lo:hi]>ord0;next_admits=(o[:,14]>0)&later;rejects=(o[:,0]==3)&later
 z.update(parent_cash=float(o[i,5]/100.),parent_reserve=parent_res,parent_cliff=int(parent_res<0),chain_cliff=int(np.min(after)<0),chain_min_reserve=float(np.min(after)),chain_count=len(next3),chain_deficit=float(max(0,-np.cumsum(next3).min())) if len(next3) else 0.,subsequent_admitted=int(next_admits.sum()),subsequent_margin_reject=int(rejects.sum()),no_later_admission=int(later.any() and not next_admits.any()),parent_late=int(o[i,7]),parent_gap=int(o[i,6]));return z

def one(task):
 a=A;lo,lat=task;hi=int(np.searchsorted(TM,TM[lo]+HORIZON,'left'))
 try:
  if hi<=lo or TM[hi-1]+31000>=a.times[-1]:raise ValueError('boundary')
  b,br,v=a.run(lo,hi,lat,collect=1);rows=[];sel=[]
  if len(v):
   reject=v[:,2]==0;role=v[:,6]>0;age=v[:,4];mark=v[:,5]
   # Candidate roles pre-specified; add initial adversity and late relapse, not the best eventual exit.
   masks=[~reject,reject&~role&(age<1),reject&role&(mark<0),reject&~role&(age>=3),reject&role&(age>=7),reject&(age>=14)]
   for mask in masks:
    for k in np.flatnonzero(mask):
     if k not in sel:sel.append(int(k));break
    if len(sel)>=5:break
  for k in sorted(sel):
   c=v[k];i,j,take=map(int,c[:3]);act=2 if take else 1;o,r,_=a.run(lo,hi,lat,(i,j,act));assert r['release_changes']==1
   done=(b[:,14]>0)&(b[:,1]<=j);assert np.array_equal(done,(o[:,14]>0)&(o[:,1]<=j)) and np.array_equal(b[done],o[done]);admitted=a.f[lo:hi]<j;assert np.array_equal(o[admitted,0],b[admitted,0]);
   mat=max(int(TM[lo]+HORIZON),int(b[b[:,14]>0,4].max()),int(o[o[:,14]>0,4].max()));B=metrics(a,b,br,lo,hi,i,mat);Z=metrics(a,o,r,lo,hi,i,mat);rec=dict(month=M,start=lo,latency=lat,first_id=lo+i,ord=j,ms=int(a.times[j]),maturity=mat,take=take,act=act,prefix=int(done.sum()),**dict(zip(F,c[3:])))
   for key in ['net','gross_loss','min_equity','access','restored','negative','late','closed','terminal_reserve','parent_cash','parent_reserve','parent_cliff','chain_cliff','chain_min_reserve','chain_count','chain_deficit','subsequent_admitted','subsequent_margin_reject','no_later_admission','parent_late','parent_gap']:
    rec['base_'+key]=B[key];rec['alt_'+key]=Z[key];rec['d_'+key]=Z[key]-B[key]
   rows.append(rec)
  return rows,dict(month=M,start=lo,latency=lat,events=len(v),paired=len(rows),base_net=br['net'],base_closed=br['closed'])
 except Exception as exc:return [],dict(month=M,start=lo,latency=lat,error=repr(exc))

def run(m):
 global A,TM,M
 A=Replay(m);TM=A.times[A.f];M=m;bucket=TM//1800000;ss=np.r_[0,np.flatnonzero(bucket[1:]!=bucket[:-1])+1];tasks=[(int(lo),lat) for lo in ss for lat in LATS];cp=D/f'wide_contexts_{m:02}.csv';bp=D/f'wide_branches_{m:02}.csv';ctx=pd.read_csv(cp).to_dict('records') if cp.exists() else [];rows=pd.read_csv(bp).to_dict('records') if bp.exists() else [];done={(int(r['start']),int(r['latency'])) for r in ctx};tasks=[k for k in tasks if k not in done][:int(os.environ.get('MAX_TASKS','999999'))];print('PENDING',m,len(tasks),flush=True)
 with get_context('fork').Pool(3) as pool:
  for i,(rr,c) in enumerate(pool.imap(one,tasks,chunksize=8)):
   rows.extend(rr);ctx.append(c)
   if (i+1)%256==0:save(bp,rows);save(cp,ctx);print(m,i+1,len(rows),flush=True)
 save(bp,rows);save(cp,ctx);print('COMPLETE',m,len(ctx),len(rows),flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
