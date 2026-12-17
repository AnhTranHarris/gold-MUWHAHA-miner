"""Evaluate past hypothesis selection only; ledger flags used after predictions, never for selection."""
from posterior import *
@nb.njit(cache=True)
def pick(t,ready,v,window):
 n=len(t);dq=np.empty(n,np.int32);lo=hi=j=0;out=np.full(n,-1,np.int32);side=np.empty(n,np.int32);best=np.empty(n,np.float32)
 for k in range(n):
  side[k]=0 if v[k,0]>=v[k,1] else 1;best[k]=v[k,side[k]]
 for i in range(n):
  while j<n:
   if ready[j]==0:j+=1;continue
   if ready[j]>t[i]:break
   while hi>lo and best[dq[hi-1]]<=best[j]:hi-=1
   dq[hi]=j;hi+=1;j+=1
  while lo<hi and ready[dq[lo]]<t[i]-window:lo+=1
  if hi>lo:out[i]=dq[lo]
 return out,side
rows=[]
for tag,horizons,windows in [('',(3,8,20),(15000,120000)),('fast',(.5,1.5,3),(5000,30000))]:
 for m in range(5,10):
  z=np.load(U/f'meta{m:02}.npz');t,p,y,c=[z[k] for k in ('t','base','ys','cal')];raw=np.memmap(W/f'raw{tag}{m:02}.bin',RAW,'r',shape=(len(t),3));pv=np.load(W/f'postscore{tag}{m:02}.npy');a=old.ref(m)
  for h,horizon in enumerate(horizons):
   r=raw[:,h];ready=np.ascontiguousarray(r['ready']);entry=r['entry']
   for w in windows:
    for name,v in [('initial_score',p),('economic',r['u']),('posterior',pv[:,h])]:
     k,s=pick(t,ready,np.ascontiguousarray(v),w);ix=c&(k>=0);kk=k[ix];d=s[kk];hit=y[kk,d];refi=np.searchsorted(a[:,2],t[ix]-2000,side='right')-1;valid=refi>=0;ri=np.maximum(refi,0);match_recent=valid&(abs(entry[kk]-a[ri,2])<=1000)&(np.where(d==0,1,-1)==a[ri,4]);rows.append(dict(tag=tag or 'slow',month=m,horizon=horizon,window_ms=w,method=name,query_count=int(ix.sum()),local_hits=int(hit.sum()),recent_ref_hits=int(match_recent.sum()),valid_recent=int(valid.sum())))
 df=pd.DataFrame(rows);df.to_csv(R/'past_selection_diagnostic.csv',index=False)
g=df.groupby(['tag','horizon','window_ms','method'])[['query_count','local_hits','recent_ref_hits','valid_recent']].sum();g['local_precision']=g.local_hits/g.query_count;g['recent_ref_accuracy']=g.recent_ref_hits/g.valid_recent;print(g.to_string())
