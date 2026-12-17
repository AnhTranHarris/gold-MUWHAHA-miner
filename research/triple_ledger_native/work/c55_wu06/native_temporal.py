"""Causal native shadow: full inherited 17 blocks, actual observed settlements, 2 paired books,
physical/jump bridge, multitemporal class evidence and regime-specific adaptive correction.
No original code, authority, admission or downstream modifications.
"""
from temporal_model import *
from soft_bridge_api import soft
from native_bridge import load,native_context,actual_prediction,vector,R
import time
def dataset(m,path,offset=0):
 z=load(path);F,blocks=native_context(z);meta=z['meta'];d=meta[:,1];clock=meta[:,2];n=len(d)
 receipt=json.load(open(path/'progress.json'));q=tape(m)[:receipt['received_quotes']]
 r=np.fromfile(path/'matured_dollar_time.bin',R);assert (r['ready']<r['observed']).all() and (r['observed']<len(q)).all()
 assert len(r)==receipt['matured_dollar_time_records'];assert np.array_equal(q['t'][d],clock)
 pair={};act=np.full((n,2),np.nan);at=np.full((n,2),np.iinfo('i8').max,'i8')
 for rr in r:
  i=int(rr['tid'])//2;b,s=int(rr['book']),int(rr['side'])
  assert int(rr['fill'])==d[i]+1
  if b==0:act[i,s]=rr['cash'];at[i,s]=q['t'][rr['observed']]
  else:pair.setdefault(i,{})[b,s]=rr
 ids=np.array([i for i,p in sorted(pair.items()) if len(p)==4],'i8');f=d[ids]+1
 st,pk,tr,flag,valid,ready=labels(q,f);obs=np.array([max(int(a['observed']) for a in pair[i].values()) for i in ids])
 assert (ready[valid]<obs[valid]).all()
 ids=ids[valid];st=st[valid];obs=q['t'][obs[valid]];pk=pk[valid];tr=tr[valid];f=f[valid]
 y,cash,okay=temporal(q,f);assert okay.all();np.testing.assert_array_equal(cash[:,:,-1,0],pk)
 for j,i in enumerate(ids):
  for s in range(2):assert pair[i][2,s]['cash']==tr[j,s] and pair[i][1,s]['cash']>=pk[j,s]
 c=context(q,d);g=geom(q,d);group=groups(c,clock);X=feature(g,c,clock)
 pref=np.zeros((n,3,2,3,4,5),'f4')
 if m>1:
  ref=dict(np.load((D if m>=5 else W/'c55_wu04')/f'temporal_model_m{m:02}.npz'));dp,cp,bp,di=predict(ref,X,group)
  mix=simple(cp+ref['reliability'][group]*(bp-dp));pref[:,0]=cp;pref[:,1]=bp;pref[:,2]=mix
 else:
  # Jan has no past full month; causal physical prior initialized per offer.
  for i in range(n):
   for s in (0,1):
    a,K=kernel(c[i],s,True);p=markov(a,K)
    pref[i,:,s]=p
 return dict(F=F,blocks=blocks,meta=meta,clock=clock,base=meta[:,6],month=np.full(n,m),ctx=c,geo=g,group=group,pref=pref,act=act,at=at,ids=ids+offset,obs=obs,stage=st,teacher=y,cash=cash),receipt
def distances(F):
 # Full original numeric blocks (not a reduced feature set), exact dense float64 metric.
 f=F.astype('f8');nr=np.einsum('ij,ij->i',f,f);a=np.maximum(nr[:,None]+nr[None,:]-2*(f@f.T),0)
 for i in range(0,len(f),max(1,len(f)//17)):
  j=(i*31+5)%len(f);np.testing.assert_allclose(a[i,j],np.sum((f[i]-f[j])**2),rtol=1e-8,atol=1e-8)
 return a
def weights(dist,geo,clock,i,ix,regime=False):
 if not len(ix):return np.empty(0)
 dd=dist[i,ix];dd=dd/max(float(np.median(dd)),1e-8)
 if regime:
  g=np.mean((geo[ix]-geo[i])**2,1);dd+=g/max(float(np.median(g)),1e-8)
 age=clock[i]-clock[ix];assert (age>=0).all()
 w=np.exp(-np.minimum(dd,100))*(.5*np.exp(-age/120000)+.5*np.exp(-age/1800000)+.05)
 return w/max(w.max(),1e-30)
def outcomes(p):
 # WU03 destructiveness, profitable passage, recovery at each landmark.
 return np.stack([p[...,1]+p[...,4],p[...,2]+p[...,3]+p[...,4],p[...,3]],-1)
def projection(X,dim,seed):
 # Dense random projection maps *every* original coordinate. Pointwise row normalization: no future normalization.
 rng=np.random.default_rng(seed);v=rng.normal(size=(X.shape[1],dim)).astype('f4')/np.sqrt(dim)
 x=X@v
 return (x/(1+np.linalg.norm(X,axis=1,keepdims=True))).astype('f8')
def proj_vec(x,mat):
 return np.tanh(np.arcsinh(x)@mat)/np.sqrt(mat.shape[1])
class RLS:
 def __init__(self,n,outputs):
  self.P=np.eye(n)*.5;self.B=np.zeros((n,outputs));self.n=0
 def predict(self,x):return x@self.B
 def update(self,x,y):
  v=self.P@x;den=1+x@v;err=y-x@self.B
  self.B+=(v[:,None]/den)*err[None,:];self.P-=np.outer(v,v)/den;self.n+=1
  assert np.isfinite(den) and den>0
def y_delta(cash,teacher,b):
 alt=1-b;end=cash[:,:,1];peak=cash[:,-1,0]
 dir=np.sign(end[alt]-end[b]).astype('f8')
 high=np.sign(peak[alt]-peak[b])*int(peak.max()>=150)
 hits=(peak[alt]>=LV).astype(float)-(peak[b]>=LV)
 # Destructive without later target as of each landmark, not just excursion size.
 cls=teacher[:,:,:,0];danger=(cls==1)|(cls==4)
 harm=(danger[b].astype(float)-danger[alt].astype(float)).mean()
 dur=np.tanh((teacher[b,:,:,3].mean()-teacher[alt,:,:,3].mean())/15000)
 regret=np.tanh((peak[alt]-peak[b])/300.)
 return np.r_[dir,high,hits,regret,harm,dur]
def joint_score(s):
 # One unit each for timely direction, high-dollar advantage, and negative-path improvement.
 # No trade admission threshold. A positive expected cooperative utility proposes a side correction.
 return (s[:4].mean()+.5*s[4]+.25*s[5:8].mean()+.25*s[8]+.5*s[9]+.125*s[10])
def metrics(a,choose):
 ids=a['ids'];cash=a['cash'];y=a['teacher'];base=a['base'];res=[]
 for m in np.unique(a['month']):
  j=np.flatnonzero((a['month'][ids]==m)&np.isin(base[ids],[0,1]));ix=ids[j];row=np.arange(len(j));p=cash[j,:,-1,0];ref=p[row,base[ix]]
  rel=(p.max(1)>=150)&(p[:,0]!=p[:,1]);good=(ref==p.max(1))&rel;cmp=[]
  for k,name in enumerate(['inherited','native_context_control','bridge_30_specialist','geometry_temporal','bridge_temporal','adaptive_regime_cooperation']):
   v=choose[ix,k];got=p[row,v];ok=(got==p.max(1))&rel;h=[]
   for t,sec in enumerate(H):
    end=cash[j,:,t,1];elig=end[:,0]!=end[:,1];h.append(dict(sec=int(sec),n=int(elig.sum()),correct=int(((end[row,v]==end.max(1))&elig).sum())))
   cls=y[j,v,:,:,0] # matched selected-side path; no actual counterfactual
   danger=((cls==1)|(cls==4))
   cmp.append(dict(method=name,matched=len(j),switches=int((v!=base[ix]).sum()),target_superior=int(ok.sum()),rescue=int((ok&~good).sum()),damage=int((~ok&good).sum()),horizons=h,target_hits=[int((got>=l).sum()) for l in LV],virtual_peak_cents=int(got.sum()),destructive_counts=danger.sum(0).tolist()))
  res.append(dict(month=int(m),matched=len(j),unique_high_dollar=int(rel.sum()),comparisons=cmp))
 return res
def run():
 paths=[(1,W/'c55_wu03/m01_fast'),(2,W/'c55_wu04/m02_fast'),(3,W/'c55_wu04/m03_fast')]
 if '--april' in sys.argv:paths.append((4,W/'c55_wu04/m04_fast'))
 if '--may' in sys.argv:paths.append((5,D/'m05_fast'))
 if '--june' in sys.argv:paths.append((6,D/'m06_fast'))
 rows=[];receipts=[];offset=0
 for m,p in paths:
  z,r=dataset(m,p,offset);rows.append(z);receipts.append(r);offset+=len(z['clock'])
 assert all(z['blocks']==rows[0]['blocks'] for z in rows)
 a={k:np.concatenate([z[k] for z in rows]) for k in rows[0] if k!='blocks'}
 F,clock,base,ids,obs,cls,st=[a[k] for k in ('F','clock','base','ids','obs','teacher','stage')]
 assert (np.diff(clock)>=0).all();n=len(clock);Y=np.eye(5,dtype='f4')[cls[...,0]]
 dist=distances(F);G=a['geo'];R0=projection(F,96,55041);del F;del a['F'];print('loaded',n,len(ids),flush=True)
 # Four distinct candidate residual models use the same entire original native base context.
 # Extra temporal and bridge geometry is appended, never substitutes the native input.
 rng=np.random.default_rng(55042)
 # Build deterministic feature projections after deriving first feature dimensions.
 M=[];train=[];Xs=[];scores=np.zeros((n,4,11),'f4');adaptive=np.zeros((n,11),'f4')
 P=np.empty((n,2,5,3,4,5),'f4');A=np.empty((n,2,2),'f4');choose=np.tile(base[:,None],(1,6))
 quality=[];global_count=0;local_count=np.zeros(45);p_error=np.zeros((2,3,3,4));p_local=np.zeros((45,2,3,3,4))
 # Models for native correction reliability, separate from probability model reliability.
 err_sum=np.zeros((4,11));loc_err=np.zeros((45,4,11));lc=np.zeros(45)
 order=np.argsort(obs,kind='stable');cursor=0;seen=[]
 def map_extra(extra,k):
  if len(M)<=k:M.append(rng.normal(size=(len(extra),64))/np.sqrt(max(1,len(extra))))
  return proj_vec(extra,M[k])
 for i in range(n):
  while cursor<len(order) and obs[order[cursor]]<clock[i]:
   j=int(order[cursor]);cursor+=1;u=int(ids[j]);assert u<i;seen.append(j)
   g0=a['group'][u]
   global_count+=1;local_count[g0]+=1
   pe=((P[u,:,:3]-Y[j,:,None])**2).sum(-1);p_error=.995*p_error+pe;p_local[g0]=.985*p_local[g0]+pe
   if base[u] not in (0,1):continue
   yd=y_delta(a['cash'][j],cls[j],int(base[u]));e=(scores[u]-yd)**2
   err_sum=.995*err_sum+e;loc_err[g0]=.985*loc_err[g0]+e;lc[g0]+=1
   for k in range(4):train[k][int(base[u])].update(Xs[u][k],yd)
  past=np.array(seen,'i8');prior=ids[past];w=weights(dist,G,clock,i,prior,True);wc=w.sum();g=int(a['group'][i])
  # Separate actual settlement evidence, only actual selected-side rows delivered strictly earlier.
  act=np.where(a['at']<clock[i],a['act'],np.nan);sel=np.flatnonzero(np.isfinite(act).any(1))
  aw=weights(dist,G,clock,i,sel,True);A[i]=actual_prediction(act,sel,aw) if len(sel) else np.tile([.5,0],(2,1))
  # Per-head native empirical likelihood + exact KL bridge + previously frozen reference geometry.
  for s in range(2):
   p,K=kernel(a['ctx'][i],s,True);phy=markov(p,K);ref=a['pref'][i,0,s];refmix=a['pref'][i,2,s]
   direct=(np.einsum('n,nlhc->lhc',w,Y[past,s])+8*ref)/(wc+8)
   target=marginals(st[past,s],w,marginal_reference(p,K),12)
   J,e,it,r=soft(p,K,target);quality.append((i,s,e,it,r));bridge=markov(p,J) if e<2e-6 else direct
   # Conditional reliability of exact direct, solver and frozen reference.
   # Keep every posterior, combine by prequential skill independent of current label.
   P[i,s,0]=direct;P[i,s,1]=bridge;P[i,s,2]=refmix;P[i,s,3]=ref
   # Learn per-regime event reliability per head from prior delivered forecasts.
   # Loss accumulator per expert maintained separately below through running state (see model error).
   # Use empirical evidence weight and earlier OOF reference bridge reliability.
   pe=(p_error[s]+p_local[g,s])/(max(1,min(global_count,200))+max(1,min(local_count[g],66)))
   rel=np.exp(-4*(pe-pe.min(0)));rel/=rel.sum(0);P[i,s,4]=np.sum(rel[...,None]*P[i,s,:3],axis=0)
  pr=P[i];A0=A[i];o=outcomes(pr)
  # WU03 reciprocal actual/profit/loss feature retained; broaden to all landmarks, probabilities and regime information.
  legacy=vector(A0,o[:,1,:,-1])
  geom0=vector(A0,o[:,0,:,-1])
  full=np.r_[legacy,geom0,pr[:,[0,1,2,4]].ravel(),a['geo'][i],a['ctx'][i,1:]]
  directextra=np.r_[geom0,pr[:,[0,3]].ravel(),a['geo'][i],a['ctx'][i,1:]]
  native=np.r_[1.,R0[i],np.cos(4*R0[i])/np.sqrt(len(R0[i]))]
  ex=[np.r_[A0.ravel(),a['geo'][i]],legacy,directextra,full]
  xx=[np.r_[native,map_extra(x,k)] for k,x in enumerate(ex)];Xs.append(xx)
  if not train:train=[[RLS(len(x),11),RLS(len(x),11)] for x in xx]
  b=int(base[i])
  if b in (0,1):
   for k in range(4):scores[i,k]=train[k][b].predict(xx[k])
   if scores[i,0,5]>0 and scores[i,0,8]>0:choose[i,1]=1-b
   if scores[i,1,5]>0 and scores[i,1,8]>0:choose[i,2]=1-b
   if joint_score(scores[i,2])>0:choose[i,3]=1-b
   if joint_score(scores[i,3])>0:choose[i,4]=1-b
   # Blend every expert according to earlier prequential losses, with regime shrinkage.
   # No use of future label, no frequency suppression, no new inherited cutoff.
   loss=(err_sum+loc_err[g])/(max(1,min(global_count,200))+max(1,min(lc[g],66)))
   ww=np.exp(-3*(loss-loss.min(0)));ww/=ww.sum(0)
   adaptive[i]=(ww*scores[i]).sum(0)
   if joint_score(adaptive[i])>0:choose[i,5]=1-b
  if i%200==0:print('issued',i,'prior',len(past),'elapsed',round(time.monotonic()-start,1),flush=True)
 res=metrics(a,choose);q=np.asarray(quality);probs=[]
 for m in np.unique(a['month']):
  j=np.flatnonzero(a['month'][ids]==m);p=P[ids[j]]
  yp=Y[j]
  # each expert's joint-class Brier across complete matched native paired cases
  b=np.mean(np.sum((p-yp[:,:,None])**2,axis=-1),axis=(0,1,3,4))
  probs.append(dict(month=int(m),count=len(j),joint_brier_direct_bridge_reference_own_adaptive=b.tolist()))
 r=dict(features=rows[0]['blocks'],quotes=sum(x['received_quotes'] for x in receipts),native_offers=n,paired=len(ids),matured_records=sum(x['matured_dollar_time_records'] for x in receipts),prior_feedback=cursor,solves=len(q),converged=int((q[:,2]<2e-6).sum()),max_gradient=float(q[:,2].max()),probability_scores=probs,results=res,receipts=receipts,authority_changed=False,full_month=False)
 np.savez_compressed(D/'native_temporal_predictions.npz',clock=clock,base=base,month=a['month'],ids=ids,obs=obs,classes=cls,cash=a['cash'],A=A,P=P,scores=scores,adaptive=adaptive,choose=choose,quality=q)
 np.savez_compressed(D/'native_temporal_terminal_models.npz',**{f'B{k}_{s}':t.B for k,mod in enumerate(train) for s,t in enumerate(mod)},**{f'P{k}_{s}':t.P for k,mod in enumerate(train) for s,t in enumerate(mod)},**{f'extra_{k}':p for k,p in enumerate(M)},global_error=err_sum,local_error=loc_err,probability_error=p_error,probability_local_error=p_local,global_count=global_count,local_count=local_count,correction_local_count=lc)
 (D/'native_temporal_result.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
if __name__=='__main__':start=time.monotonic();run()
