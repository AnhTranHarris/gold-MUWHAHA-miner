"""Second widening pass: explicit side/ledger specialists and maturity-gated
hierarchical residual correction. All test periods chronological, no authority."""
from train import *
from data import load,W,QT
from collections import defaultdict
import heapq

def directional_read(m):
 d=entry_read(m);path=W/{1:'c55_wu03',2:'c55_wu04',3:'c55_wu04',4:'c55_wu04',5:'c55_wu06',6:'c55_wu06'}[m]/f'm{m:02}_fast'
 z=load(path);assert np.array_equal(d['meta'],z['meta'])
 xs=[]
 for s in (0,1):
  own=z['route_value'][:,:,s];valid=z['route_valid'][:,:,s];peer=z['route_value'][:,:,1-s];pv=z['route_valid'][:,:,1-s]
  pub=z['publication'][:,:,:,s].astype('f4');pt=pub[...,3];pub[...,3]=np.where(pt>=0,z['meta'][:,1,None,None,None]-pt,-1)
  x=np.column_stack([d['X'],np.arcsinh(np.where(valid,own,0)).reshape(len(own),-1),valid.reshape(len(own),-1),np.arcsinh(np.where(valid&pv,own-peer,0)).reshape(len(own),-1),np.arcsinh(pub).reshape(len(own),-1)]).astype('f4')
  xs.append(x)
 d['sideX']=np.stack(xs,axis=1);return d
def direction_fit(ds):
 mod={}
 for s in (0,1):
  x=[];profit=[];loss=[];ax=[];ay=[];px=[];pb=[];pd=[]
  for d in ds:
   i=np.flatnonzero(d['matched']);X=d['sideX'][i,s];y=d['teacher'][i,:,0];low=d['teacher'][i,:,2];valid=np.isfinite(d['actual'][i,s])
   x.append(X);profit.append(y[:,s]>=150);loss.append((low[:,s]<=-150)&(y[:,s]<150));ax.append(X[valid]);ay.append(d['actual'][i,s][valid]>0)
   take=d['base'][i]!=s;px.append(np.column_stack([X[take],(X-d['sideX'][i,1-s])[take]]));a=y[take,s];b=y[take,1-s]
   pb.append((a>=150)&(a-b>=25));pd.append((b>=150)&((a<150)|(a-b<=-25)))
  X=np.concatenate(x);P=np.concatenate(px);mod[s]=dict(profit=classifier(X,np.concatenate(profit)),loss=classifier(X,np.concatenate(loss)),actual=classifier(np.concatenate(ax),np.concatenate(ay)),benefit=classifier(P,np.concatenate(pb)),damage=classifier(P,np.concatenate(pd)))
 return mod
def direction_test(d,mod):
 i=np.flatnonzero(d['matched']);b=d['base'][i];X=d['sideX'][i];sides=[];pairs=np.empty((len(i),2))
 for s in (0,1):
  M=mod[s];x=X[:,s];sides.append(np.column_stack([pred(M[k],x) for k in ('profit','loss','actual')]))
  alt=b!=s;pairs[alt]=np.column_stack([pred(M[k],np.column_stack([x[alt],(x-X[:,1-s])[alt]])) for k in ('benefit','damage')])
 side=np.stack(sides,1);r=np.arange(len(b));p=side[r,b];a=side[r,1-b];v=pairs
 # Prior prescribed asymmetric odds; permissive separate-head comparison
 # retained diagnostically to expose damage, not to select winners afterward.
 gates=[a[:,0]-p[:,0]>=.05,(a[:,0]-p[:,0]>=.05)&(a[:,1]<=p[:,1]+.05)&(a[:,2]>=p[:,2]-.05)&(v[:,0]>=.55)&(v[:,1]<=.20)&(v[:,0]>=2*v[:,1])]
 return {k:esummary(d,i,b,np.where(g,1-b,b)) for k,g in zip(('side_specific_profit','side_specific_cooperative'),gates)},side,pairs

def adaptive(d,p,q):
 a=d['a'];identity=a['identity'];st,end,base=d['st'],d['end'],d['base'];N=len(base)
 # Two levels: exact action target/time class relative to source action;
 # local additionally uses actual causal recovery, shape and age. A third
 # broad level shares across sides, but retains independent role forecasts.
 action=a['X'][:,-5:];shape=np.sinh(a['X'][:,172:192])
 rg=np.column_stack([np.digitize(shape[:,0],[-1,0,1.5,3,5]),np.digitize(shape[:,5],[3,7,15,20,25]),np.digitize(shape[:,4],[.5,1.5]),np.digitize(shape[:,10],[0])])
 klass=np.column_stack([np.digitize(action[:,1],[.01,1.5,3,5,8]),np.digitize(action[:,2],[.1,1,3,7,15]),action[:,3]>.5]).astype(int)
 def keyset(i,b):
  fam=int(identity[i,3]);s=int(identity[i,1]);v=(fam,*klass[i],*klass[b]);return(v,v+(s,),v+(s,*rg[i]))
 # Weight each context/contract class per completed fill, not individual
 # alternatives. Label maturity occurs after strict recorded source frontier.
 memory={};pending=[];updates=0;unique=set();last=-1
 choices=np.tile(base,(3,1));chron=np.argsort(identity[base,2],kind='stable')
 # Each state stores decayed weighted residual, benefit, damage, raw delta.
 def recent(k,now):
  if k not in memory:return np.zeros(5)
  t,h=memory[k];return h*np.exp(-max(0,now-t)/180000)
 for g in chron:
  s,e,b=st[g],end[g],base[g];j=int(identity[b,2]);now=int(q['t'][j]);last=j
  while pending and pending[0][0]<j:
   ready,h=heapq.heappop(pending);hb=base[h];ts=int(q['t'][ready]);batch=defaultdict(list)
   for u in range(st[h],end[h]):
    if u==hb:continue
    y=np.array([np.clip(d['Y'][u]-p[u,0],-1500,1500),float(d['benefit'][u]),float(d['det'][u]),np.clip(d['Y'][u],-1500,1500)])
    for k in keyset(u,hb):batch[k].append(y)
   for k,v in batch.items():
    # maximum 12 age/family/side anchors per side, conservatively fractional.
    w=1/12;memory[k]=(ts,recent(k,ts)+np.r_[w,w*np.mean(v,axis=0)])
   updates+=1;unique.add(int(identity[hb,0]))
  for mode in range(3):
   best=-1e9
   for u in range(s,e):
    if u==b:continue
    keys=keyset(u,b);ss=[recent(k,now) for k in keys];v,pr,loss=p[u];support=0;emp=0
    # Partial pooling: broader evidence first, local residual next. Sparse
    # local observations cannot defeat independently trained loss estimates.
    for k,h in enumerate(ss):
     w=h[0];z=w/(w+[3,2,1.5][k]);v=(1-z)*v+z*(p[u,0]+h[1]/max(w,1e-9));pr=(1-z)*pr+z*h[2]/max(w,1e-9);loss=(1-z)*loss+z*h[3]/max(w,1e-9)
     if w>0:support=max(support,w);emp=h[4]/max(w,1e-9) if w>=1 else emp
    if mode==0:allowed=v>=25 and support>=.5
    elif mode==1:allowed=v>=25 and support>=1 and pr>=.55 and loss<=.20 and pr>=2*loss
    else:allowed=v>=50 and ss[2][0]>=1.5 and emp>=25 and pr>=.65 and loss<=.10 and pr>=3*loss
    utility=v*(1-loss)
    if allowed and utility>best:best=utility;choices[mode,g]=u
  ready=int(a['y'][b,8]);assert ready>j;heapq.heappush(pending,(ready,int(g)))
 return choices,dict(groups_updated=updates,distinct_completed_fills=len(unique),pending=len(pending),last_prediction_ordinal=last)
def main():
 result={};ds=[directional_read(m) for m in range(1,7)]
 for m in range(2,7):
  mod=direction_fit(ds[:m-1]);er,side,pair=direction_test(ds[m-1],mod);result[m]={'directional':er}
  joblib.dump(mod,D/f'directional_model_m{m:02}.joblib',compress=3);np.savez_compressed(D/f'directional_predictions_m{m:02}.npz',side=side,pair=pair)
  if m>=3:
   d=hold_read(m);p=np.load(D/f'hold_predictions_m{m:02}.npz')['p'];q=np.memmap(W/'runtime/tl_range05_scratch/raw'/f'month{m:02}.bin',QT,'r')
   choices,r=adaptive(d,p,q);rr={}
   for k,c in zip(('adaptive_profit','adaptive_asymmetric','adaptive_local_safety'),choices):rr[k]=summary(d,c)
   result[m]['adaptive']=rr;result[m]['maturity']=r;np.savez_compressed(D/f'adaptive_predictions_m{m:02}.npz',choice=choices,base=d['base'])
  (D/'refinement_results.json').write_text(json.dumps(result,indent=2)+'\n');print(m,json.dumps(result[m]),flush=True)
if __name__=='__main__':main()
