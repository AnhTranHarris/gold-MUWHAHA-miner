"""Joint target-entry failure and correct-direction damage evidence.
Native parent is never modified; all candidate directions are shadow forecasts.
Every issued prediction uses only earlier native-detected settlement events.
"""
from pathlib import Path
import sys,ctypes as C,time,json
D=Path(__file__).resolve().parent;W=D.parent
sys.path.insert(1,str(W/'c55_wu05'))
from disagreement import get_data,proposals,projection,distances,PATHS
import numpy as np
from scipy.stats import beta
lib=C.CDLL(str(D/'zone.so'));P=C.c_void_p;I=C.c_int
lib.labels_zone.argtypes=[P,P,I,P,P];lib.labels_zone.restype=I
lib.coupling.argtypes=[P,P,P,P];lib.coupling.restype=I
lib.soft_predict.argtypes=[P,P,I,I,I,P];lib.soft_predict.restype=None
lib.soft_update.argtypes=[P,P,P,I,I,I,P,C.c_double];lib.soft_update.restype=None
L=np.array([150,300,500]);hw=np.array([.1,.2,.3,.4]);lw=np.array([.6,.25,.15])
METHODS=['parent','follow_profit_conflict','wu05_credible_conflict','local_2x_conflict','ot_2x_conflict','online_2x_conflict','ensemble_2x_conflict','ensemble_1x_conflict','calibrated_2x_conflict','ensemble_2x_all','calibrated_2x_all']
def ptr(a):return a.ctypes.data
def labels(c,b):
 c=np.ascontiguousarray(c,dtype='i4');b=np.ascontiguousarray(b,dtype='i8');y=np.zeros((len(b),3),'i4');z=np.zeros(len(b),'i4')
 assert lib.labels_zone(ptr(c),ptr(b),len(b),ptr(y),ptr(z))==0
 # independent vectorized parity on every label
 h=c[np.arange(len(b)),b,:,0];a=c[np.arange(len(b)),1-b,:,0]
 x=np.where(h[:,None,:]>=L[None,:,None],np.arange(4),4).min(-1);v=np.where(a[:,None,:]>=L[None,:,None],np.arange(4),4).min(-1)
 np.testing.assert_array_equal(y,x*5+v)
 np.testing.assert_array_equal(z,np.where((h[:,-1]>=150)&(a[:,-1]>=150),np.where(h[:,-1]>a[:,-1],0,np.where(h[:,-1]<a[:,-1],1,2)),-1))
 return y,z
class Online:
 def __init__(self,d,h,k):
  self.w=np.zeros((h,k,d));self.g=np.zeros_like(self.w);self.h=h;self.k=k;self.d=d;self.n=0
 def predict(self,x):
  r=np.empty((self.h,self.k));lib.soft_predict(ptr(x),ptr(self.w),self.d,self.h,self.k,ptr(r));return r
 def update(self,x,y):
  v=np.ascontiguousarray(y,dtype='i4');lib.soft_update(ptr(x),ptr(self.w),ptr(self.g),self.d,self.h,self.k,ptr(v),.15);self.n+=1
def coupling(r,a,b):
 r=np.ascontiguousarray(r,'f8');a=np.ascontiguousarray(a,'f8');b=np.ascontiguousarray(b,'f8');v=np.empty_like(r)
 status=lib.coupling(ptr(r),ptr(a),ptr(b),ptr(v))
 if status:return np.einsum('li,lj->lij',a,b).reshape(3,25),False
 z=v.reshape(3,5,5);assert np.max(np.abs(z.sum(2)-a))<2e-9 and np.max(np.abs(z.sum(1)-b))<2e-9
 return v,True
def bin_marg(a,side):
 # Inherited WU04 adaptive probability distributions (not replacement):
 # clip numerics, then monotone cumulative probability of touching zone.
 f=a['P'][np.arange(len(side)),side,4,:,:,2:].sum(-1).astype('f8')
 f=np.maximum.accumulate(np.clip(f,0,1),axis=-1)
 z=np.diff(np.concatenate([np.zeros_like(f[...,:1]),f,np.ones_like(f[...,:1])],-1),axis=-1)+1e-6
 return z/z.sum(-1,keepdims=True)
def events(v,d):
 q=v.reshape(3,5,5);r=np.array([[t[h+1:,:h+1].sum() for h in range(4)] for t in q]);harm=np.array([[t[:h+1,h+1:].sum() for h in range(4)] for t in q]);both=q[0,:4,:4].sum()
 return r,harm, float(harm[0,-1]+both*d[0]),float(r[0,-1]+both*d[1]), float(q[0,:4,:].sum()),float(q[0,:,:4].sum())
def gate(e,penalty):
 r,h,d,a,p,alt=e
 timely=np.sum(lw[:,None]*hw[None,:]*(r-h))
 return (r[0,-1]>penalty*d and p<.5 and alt>p and a>d and timely>0)
def calibrate(j,ix,groups,role,clock,rr,gg,truth_r,truth_d,conf):
 # One outcome-weight per half-hour block, to mitigate clustering; no
 # interpretation as formal coverage guarantee. Strictly delivered candidates only.
 j=np.asarray(j,'i8')
 if len(j)==0:return False,0,0.,1.
 same=(role[ix[j]]==rr)&(groups[ix[j]]//9==gg//9)&(conf[ix[j]])
 j=j[same] if conf is not None else j
 if len(j)==0:return False,0,0.,1.
 block=clock[ix[j]]//1800000;_,inv=np.unique(block,return_inverse=True);n=np.bincount(inv);cnt=len(n)
 sr=(np.bincount(inv,weights=truth_r[j])/n).sum();sd=(np.bincount(inv,weights=truth_d[j])/n).sum()
 lo=float(beta.ppf(.10,1+sr,1+cnt-sr));hi=float(beta.ppf(.90,1+sd,1+cnt-sd))
 return bool(cnt>=8 and lo>2*hi),cnt,lo,hi
def fit(a,prior_credible):
 b=a['base'];side=np.clip(b,0,1);ids=a['ids'];n=len(b);g=a['group'];clock=a['clock'];rr=np.arange(n)
 A,B,src=proposals(a,'primary');valid=np.isin(b,[0,1]);conf=(A>=0)&(B>=0)&(A!=B)&valid
 role=np.where(conf,2*src+(b==B),4)
 def tag(z):return np.where(z<0,0,np.where(z==b,1,2))
 sa,sp,sl=map(tag,[a['sa'],a['sp'],a['sl']]);pattern=sa+3*sp+9*sl
 geo=a['geom'];proj=a['proj'];extra=np.column_stack([a['raw'],a['roll'],a['P'][rr,side].reshape(n,-1),a['P'][rr,1-side].reshape(n,-1),a['A'][rr,side],a['A'][rr,1-side],a['loss'][rr,side]-a['loss'][rr,1-side],geo,a['ctx'][:,1:],np.eye(5)[role],np.eye(3)[sa],np.eye(3)[sp],np.eye(3)[sl]])
 ext=projection(np.arcsinh(extra).astype('f4'),100,55071)
 X=np.ascontiguousarray(np.column_stack([np.ones(n),proj,ext,np.cos(4*proj)/np.sqrt(proj.shape[1]),np.eye(5)[role]/2,np.eye(3)[sa]/2,np.eye(3)[sp]/2,np.eye(3)[sl]/2,np.eye(3)[g%3]/2,np.eye(5)[g//9]/2]),'f8')
 ma=bin_marg(a,side);mb=bin_marg(a,1-side)
 Y,Z=labels(a['cash'],b[ids]);one=np.eye(25)[Y];both=np.eye(3)[np.maximum(Z,0)]*(Z>=0)[:,None]
 ac=a['act'][ids,b[ids]];el=a['elapsed'][ids,b[ids]];ok=np.isfinite(ac)&(el>=15000)&(el<=30000)
 obs=np.maximum(a['obs'],a['at'][ids,b[ids]]);assert np.all(obs[ok]>clock[ids[ok]])
 pp=a['cash'][np.arange(len(ids)),b[ids],-1,0];aa=a['cash'][np.arange(len(ids)),1-b[ids],-1,0]
 rescue=(pp<150)&(aa>=150);damage=(pp>=150)&(pp>aa)
 # Keep all past outcomes, regardless of initial A/P agreement.
 order=np.argsort(obs,kind='stable');k=0;seen=[];cal=[]
 p=np.zeros((n,4,3,25),'f4');d=np.zeros((n,4,3),'f4');risk=np.zeros((n,4,3,4,2),'f4');dr=np.zeros((n,4,4),'f4')
 elig=np.zeros((n,4),'?');calstat=np.zeros((n,3));pick=np.tile(b[:,None],(1,len(METHODS)))
 pick[conf,1]=B[conf];pick[:,2]=prior_credible
 online=Online(X.shape[1],3,25);od=Online(X.shape[1],1,3)
 glob=np.zeros((3,25));gd=np.ones(3);gl=np.zeros((3,3));gc=0.
 err=np.zeros((5,3,3));count=np.zeros((5,3));globalerr=np.zeros((3,3));globalcnt=np.zeros(3)
 derr=np.zeros((5,3));dc=np.zeros(5)
 fail=0
 for i in range(n):
  while k<len(order) and obs[order[k]]<clock[i]:
   j=int(order[k]);k+=1;u=int(ids[j]);assert u<i
   if not ok[j]:continue
   # Prequential losses compare earlier issued forecasts, not fitted-on-current predictions.
   e=np.sum((p[u,:3]-one[j])**2,axis=-1)
   r=int(role[u]);globalerr=.995*globalerr+e;globalcnt=.995*globalcnt+1;err[r]=.99*err[r]+e;count[r]=.99*count[r]+1
   if Z[j]>=0:
    ee=((d[u,:3]-both[j])**2).sum(-1);derr[r]=.99*derr[r]+ee;dc[r]=.99*dc[r]+1;gd+=both[j];od.update(X[u],np.array([Z[j]],'i4'))
   online.update(X[u],Y[j]);glob+=one[j];gc+=1;seen.append(j)
   if elig[u,3]:cal.append(j)
  jj=np.asarray(seen,'i8');ix=ids[jj];baseprior=np.einsum('li,lj->lij',ma[i],mb[i]).reshape(3,25)
  if len(ix):
   dd=a['dist'][i,ix];dg=np.mean((geo[ix]-geo[i])**2,1);age=clock[i]-clock[ix];assert (age>0).all()
   w=np.exp(-np.minimum(dd/(np.median(dd)+1e-8)+dg/(np.median(dg)+1e-8),60))*(.08+.46*np.exp(-age/120000)+.46*np.exp(-age/1800000))
   w*=1+(role[ix]==role[i])+(pattern[ix]==pattern[i])+(g[ix]==g[i]);w/=max(w.max(),1e-20)
   # Effective weighted support and shrinkage: probability estimates retain all categories.
   G=(glob+5*baseprior+1e-4)/(gc+5+25e-4)
   loc=(np.einsum('i,ijk->jk',w,one[jj])+8*G)/(w.sum()+8)
   bothloc=(w@both[jj]+6*gd/gd.sum())/(w@both[jj].sum(1)+6)
  else:loc=baseprior;bothloc=np.ones(3)/3
  loc=loc/loc.sum(1,keepdims=True);q=loc.reshape(3,5,5)
  # Project onto inherited causal temporal marginal prediction; half-local
  # shrink retains empirical sequence evidence under changing market conditions.
  mm=.5*ma[i]+.5*q.sum(2);nn=.5*mb[i]+.5*q.sum(1)
  ot,converged=coupling(loc,mm,nn);fail+=not converged
  on=online.predict(X[i]);strength=online.n/(online.n+48.)
  on=strength*on+(1-strength)*loc
  odir=od.predict(X[i])[0];wdir=od.n/(od.n+24.);odir=wdir*odir+(1-wdir)*bothloc
  p[i,:3]=[loc,ot,on];d[i,:3]=[bothloc,bothloc,odir]
  # Proper-loss adaptive cooperative mixture; role-specific empirical skill
  # shrink to global. No future min/max scaling or subsequent outcome.
  er=(err[role[i]]+6*globalerr/(globalcnt+1))/(count[role[i]]+6)
  weight=np.exp(-5*(er-er.min(0)));weight/=weight.sum(0)
  p[i,3]=(p[i,:3]*weight[:,:,None]).sum(0)
  erd=derr[role[i]]/(dc[role[i]]+6);wd=np.exp(-5*(erd-erd.min()));wd/=wd.sum();d[i,3]=(d[i,:3]*wd[:,None]).sum(0)
  for m in range(4):
   e=events(p[i,m],d[i,m]);risk[i,m,:,:,0]=e[0];risk[i,m,:,:,1]=e[1];dr[i,m]=e[2:];elig[i,m]=gate(e,2)
   if conf[i] and elig[i,m]:pick[i,m+3]=1-b[i]
  e=events(p[i,3],d[i,3])
  if conf[i] and gate(e,1):pick[i,7]=1-b[i]
  if valid[i] and elig[i,3]:
   pick[i,9]=1-b[i]
   good,nb,lo,hi=calibrate(cal,ids,g,role,clock,int(role[i]),int(g[i]),rescue,damage,conf|(~conf))
   calstat[i]=nb,lo,hi
   if good:pick[i,10]=1-b[i]
   if good and conf[i]:pick[i,8]=1-b[i]
  if i%500==0:print('issue',i,'matured',len(seen),'calibration proposals',len(cal),flush=True)
 assert np.all(p>=0) and np.max(np.abs(p.sum(-1)-1))<2e-6
 assert np.all(pick[~valid]==b[~valid,None])
 assert np.all(pick[~conf,:9]==b[~conf,None])
 return dict(pick=pick,p=p,cond_both=d,risk=risk,dir_risk=dr,eligible=elig,calstat=calstat,Y=Y,Z=Z,observation=obs,actual_ok=ok,actual_cash=ac,conf=conf,role=role,pattern=pattern,trained=len(seen),coupling_failures=fail,online_w=online.w,online_g=online.g,online_both_w=od.w,online_both_g=od.g,global_counts=glob,both_counts=gd,loss=err,loss_count=count,global_loss=globalerr,global_loss_count=globalcnt,both_loss=derr,both_loss_count=dc)
def grade(a,r,prior_boundary):
 ids=a['ids'];base=a['base'][ids];row=np.arange(len(ids));c=a['cash'];pp=c[row,base,-1,0];aa=c[row,1-base,-1,0];actual=r['actual_cash'];ok=r['actual_ok']
 high=(np.maximum(pp,aa)>=150)&(pp!=aa);good=high&(pp>aa);bad=high&(aa>pp)
 rescue=(pp<150)&(aa>=150);damage=(pp>=150)&(aa<150);both=(pp>=150)&(aa>=150);neither=(pp<150)&(aa<150)
 period=[('all',np.ones(len(ids),bool)),('prior_WU05',ids<prior_boundary),('new_May_extension',(ids>=prior_boundary)&(a['month'][ids]==5)),('new_June',a['month'][ids]==6),('new_all',ids>=prior_boundary)]
 # Important: previous offers with newly matured teacher not present in WU05
 # are still prior offers; separate receipt counts rather than mislabel new offers.
 period +=[(f'month_{m}',a['month'][ids]==m) for m in np.unique(a['month'])]
 out={}
 for name,ms in period:
  for label,mask in [('actual_all',ms&ok),('actual_conflict',ms&ok&r['conf'][ids]),('actual_agreement_or_unknown',ms&ok&~r['conf'][ids])]:
   z=dict(n=int(mask.sum()),high_dollar=int((mask&high).sum()),strict_rescue_available=int((mask&rescue).sum()),strict_damage_possible=int((mask&damage).sum()),both_hit=int((mask&both).sum()),neither_hit=int((mask&neither).sum()),methods={})
   for j,k in enumerate(METHODS):
    v=r['pick'][ids,j];switch=v!=base;peak=c[row,v,-1,0];correct=(peak==np.maximum(pp,aa))&high;end=c[row,v,:,1];right=(end==c[:,:,:,1].max(1))&(c[:,0,:,1]!=c[:,1,:,1])
    z['methods'][k]=dict(switches=int((mask&switch).sum()),correct=int((mask&correct).sum()),direction_rescue=int((mask&switch&bad).sum()),direction_damage=int((mask&switch&good).sum()),strict_zone_rescue=int((mask&switch&rescue).sum()),strict_zone_damage=int((mask&switch&damage).sum()),both_hit_parent_superior_damage=int((mask&switch&both&good).sum()),neither_switched=int((mask&switch&neither).sum()),negative_actual_strict_rescue=int((mask&switch&rescue&(actual<0)).sum()),positive_actual_correct_damaged=int((mask&switch&good&(actual>0)).sum()),target_hits=[int((mask&(peak>=l)).sum()) for l in L],horizon_correct=right[mask].sum(0).tolist(),virtual_peak_sum_cents=int(peak[mask].sum()),safety_utility=int((mask&switch&rescue).sum()-2*(mask&switch&good).sum()))
   out[name+'_'+label]=z
 # prequential joint classifier performance with every matched Actual/paired outcome
 Y=np.eye(25)[r['Y']];f=r['p'][ids];brier=((f-Y[:,None])**2).sum(-1)
 err={}
 for m,ms in period:
  ix=ok&ms;err[m]=brier[ix].mean(0).tolist() if ix.any() else []
 return out,err
def main():
 final='--extended' in sys.argv
 p=np.load((D if final else W/'c55_wu05')/'native_temporal_predictions.npz')
 if final:PATHS[4]=D/'m05_fast'
 if final and int(p['month'].max())>=6 and len(PATHS)==5:PATHS.append(D/'m06_fast')
 a=get_data(p);a['proj']=projection(a['F'],96,55051);a['dist']=distances(a.pop('F'))
 # Reproduce prior WU05 confidence-adjusted comparator on precisely the new
 # causal stream; no authority changes. Same native features and teacher timing.
 if final:
  from widened import compute
  _,wp=compute(a);prior_credible=wp['pick'][:,3]
 else:prior_credible=np.load(W/'c55_wu05/widened_predictions.npz')['pick'][:,3]
 start=time.monotonic();r=fit(a,prior_credible)
 result,brier=grade(a,r,len(np.load(W/'c55_wu05/native_temporal_predictions.npz')['base']))
 suff='_may_extended' if '--may-only' in sys.argv else '' if final else '_prior'
 out=dict(native_offers=len(a['base']),paired=len(a['ids']),teachers_delivered=r['trained'],coupling_failures=r['coupling_failures'],native_blocks=a['blocks'],brier=brier,results=result,authority_changed=False,full_month=False,seconds=time.monotonic()-start)
 (D/f'protection_result{suff}.json').write_text(json.dumps(out,indent=2))
 np.savez_compressed(D/f'protection_predictions{suff}.npz',**r,ids=a['ids'],base=a['base'],month=a['month'],clock=a['clock'],cash=a['cash'],obs=a['obs'])
 for label in ('all_actual_all','new_May_extension_actual_all'):
  o=result[label];print(label,o['n'],o['high_dollar'],[(k,v['strict_zone_rescue'],v['direction_damage'],v['strict_zone_damage'],v['correct']) for k,v in o['methods'].items()],flush=True)
if __name__=='__main__':main()
