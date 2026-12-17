import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,json
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R4'));import run as a
h=a.h;W=a.W;NA=a.NA;INF=a.INF;S=64;A=6;P=C.c_void_p;lib=C.CDLL(str(D/'hazard.so'));lib.hazards.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P,P,P]
def get(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];z=np.load(W/f'sample{m}.npz');f,s,r,x,o,g,v=[z[k] for k in ['f','s','r','x','o','g','v']];n=len(f);types=np.full((n,S,A),3,'i1');cash=np.full((n,S,A),NA,'i4');req=np.full((n,S,A),-1,'i4');mark=np.full((n,S),NA,'i4');lib.hazards(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,o.ctypes.data,n,types.ctypes.data,cash.ctypes.data,req.ctypes.data,mark.ctypes.data);return q,gap,f,s,r,(x,o,g,v[:,:,0],types,cash,req,mark)
def fit(d,mask,rv,rk,mode):
 x,o,g,im,ty,ca,rr,mk=d;models=[]
 for k in range(6):
  i,j=np.where(mask[:,None]&(g==k)&(im!=NA));i,j=i[::2],j[::2];z=a.basis(x[i,j],'uniform' if mode=='cost' else 'joint');c=np.zeros((z.shape[1],1+5*A),'f4');c[0,0]=-1e4
  def ridge(z,y):
   if len(z)<100:return None
   t=z.T@z;t.flat[::len(t)+1]+=max(10,len(z)*.003);return np.linalg.solve(t,z.T@y)
  good=rk[i];v=ridge(z[good],np.clip(im[i[good],j[good]]-rv[i[good]],-2000,2000).astype('f4'))
  if v is not None:c[:,0]=v
  for b in range(A):
   t=ty[i,j,b];ok=ca[i,j,b]!=NA;delta=np.where(ok,np.clip(ca[i,j,b]-im[i,j],-2000,2000),0).astype('f4');target=np.column_stack([np.eye(4,dtype='f4')[t],delta]);v=ridge(z,target)
   if v is not None:c[:,1+5*b:6+5*b]=v
  models.append(c)
 return np.stack(models)
def predict(d,co,mode):
 x,o,g,im,ty,ca,rr,mk=d;p=np.full((*o.shape,1+5*A),0,'f4');p[:,:,0]=-10000
 for k in range(6):
  i,j=np.where(g==k);p[i,j]=a.basis(x[i,j],'uniform' if mode=='cost' else 'joint')@co[k]
 z=p[:,:,1:].reshape(*o.shape,A,5);probs=np.clip(z[:,:,:,:4],0,1);total=probs.sum(3,keepdims=True);probs=np.divide(probs,total,out=np.zeros_like(probs),where=total>0);return p[:,:,0],probs,z[:,:,:,4]
def policy(r,d,p,mode,role,t,mem=None):
 x,o,g,im,ty,ca,rr,mk=d;early,prob,delta=p;early=early.copy();value=delta.copy();st=g%3;age=x[:,:,1]*30000;acts=np.arange(3) if mode=='cost' else np.arange(3,6);prob=prob[:,:,acts];value=value[:,:,acts];elig=o>0
 if mem is not None:
  mm=mem[np.maximum(g,0),np.minimum(5,(x[:,:,1]*6).astype('i4'))];n=mm[:,:,0];w=np.minimum(.25,n/(n+300)*.25);early=early*(1-w)+w*mm[:,:,2]/np.maximum(1,n);value+=((mm[:,:,3]/np.maximum(1,n)-.5)*10*w)[:,:,None]
 for j in range(3):value[:,:,j]=np.where((age+[1000,3000,5000][j]<=29000)&(prob[:,:,j,3]<.2),value[:,:,j],-1e6)
 # early harvest: risk of decay exceeds renewal on short horizon and continuation offers poor value;
 # compare exact next quote cash against baseline in training, never condition on future test outcome.
 risk=prob[:,:,0,0]-prob[:,:,0,1];best=value.argmax(2);bestv=np.take_along_axis(value,best[:,:,None],2)[:,:,0];renew=np.take_along_axis(prob[:,:,:,1],best[:,:,None],2)[:,:,0];decay=np.take_along_axis(prob[:,:,:,0],best[:,:,None],2)[:,:,0];before=(r[:,None]<=0)|(o<r[:,None]);har=elig&before&(st==2)&(early>t)&(risk>.05)&(bestv<t);sur=elig&before&(st!=2)&(early>t+25)&(risk>.2)&(bestv<0);flag=har if role=='harvest' else sur if role=='survive' else har|sur if role=='joint' else np.zeros_like(har);er=np.where(flag,o,INF).min(1);out=np.where(er<INF,er,r).astype('i4');
 if role in ('runner','recover','joint'):
  at=elig&(o==r[:,None])&(er[:,None]==INF)&(bestv>t)&(renew>decay)&(renew>.2)
  if role=='runner':at&=st==2
  if role=='recover':at&=st!=2
  i,j=np.where(at);out[i]=rr[i,j,acts[best[i,j]]]
 return out

def memory(d,req,v,k):
 x,o,g,im,ty,ca,rr,mk=d;tab=np.zeros((6,6,6),'f8');# use only events through realized own-policy request; no future snapshots after close
 for gg in range(6):
  for t in range(6):
   i,j=np.where((g==gg)&(np.minimum(5,(x[:,:,1]*6).astype('i4'))==t)&(o>0)&(o<=req[:,None])&(im!=NA)&k[:,None]);actual=v[i];best=np.max(np.column_stack([im[i,j],ca[i,j]]),axis=1);cor=(best>0)&(best>actual);tab[gg,t]=[len(i),actual.sum(),(im[i,j]-actual).sum(),cor.sum(),(best[cor]-actual[cor]).sum(),(actual>0).sum()]
 return tab

def main(m):
 q,gap,f,s,r,d=get(m);models={};gates={};calrows=[];scores=[];prrows=[];qa=0;mem=None
 if m>1:
  pq,pg,pf,ps,pr,pd0=get(m-1);days=pq['t'][pf]//86400000;split=np.unique(days)[int(len(np.unique(days))*.65)]*86400000;fitmask=pq['t'][pf]+30000<split;cal=pq['t'][pf]>=split;rv,rk,_=h.grade(pq,pg,pf,ps,pr)
  if m>2:mem=np.load(D/f'memory_{m-2}.npy') # preceding matured own-policy history, disjoint from calibration month
  for mode in ['cost','reanchor']:
   models[mode]=fit(pd0,fitmask,rv,rk,mode);p=predict(pd0,models[mode],mode)
   for role in ['harvest','survive','runner','recover','joint']:
    for use in ([False,True] if mode=='reanchor' else [False]):
     name=mode+'_'+role+('_memory' if use else '');gates[name]=1e9;best=0
     for t in [0,10,25,50,100]:
      rq=policy(pr,pd0,p,mode,role,t,mem if use else None);z=[a.score(pq,pg,pf[cal],ps[cal],pr[cal],rq[cal],lat) for lat in [0,250]];delta=min(i['delta_cents'] for i in z);lost=max(i['lost_known'] for i in z);n=int((rq[cal]!=pr[cal]).sum());calrows.append(dict(month=m,policy=name,threshold=t,delta=delta,lost_known=lost,changed=n));
      if delta>best and lost==0 and n>=30:
       daily=[]
       for day in np.unique(days[cal]):
        mask=cal&(days==day);daily.append(min(a.score(pq,pg,pf[mask],ps[mask],pr[mask],rq[mask],lat)['delta_cents'] for lat in [0,250]))
       if len(daily)>1 and np.mean(daily)-np.std(daily,ddof=1)/np.sqrt(len(daily))>0:gates[name]=t;best=delta
  del pq,pg,pf,ps,pr,pd0,p
 reqs={'reference':r.copy()};x,o,g,im,ty,ca,rr,mk=d
 for mode,co in models.items():
  p=predict(d,co,mode);acts=range(3) if mode=='cost' else range(3,6)
  for act in acts:
   ok=(o>0)&(x[:,:,1]*30000+[1000,3000,5000][act%3]<=29000);pr=p[1][:,:,act][ok];y=ty[:,:,act][ok];prrows.append(dict(month=m,mode=mode,action=act,n=len(y),brier_sum=float(np.square(pr-np.eye(4,dtype='f4')[y]).sum()),decay=int((y==0).sum()),renewal=int((y==1).sum()),timeout=int((y==2).sum()),unknown=int((y==3).sum())))
  for name,t in gates.items():
   if not name.startswith(mode+'_'):continue
   role=name[len(mode)+1:].replace('_memory','');mm=mem if name.endswith('_memory') else None;reqs[name]=policy(r,d,p,mode,role,t,mm) if t<1e8 else r.copy();reqs['shadow_'+name]=policy(r,d,p,mode,role,25,mm)
 # independent realized cash verification for deterministic sample of events and all actions
 for i in range(0,len(f),55):
  for j in range(0,S,5):
   for b in range(A):
    k=rr[i,j,b]
    if k<=0:continue
    u=f[i];e=u+k+1;assert e<len(q) and q['t'][e]-q['t'][u]<=30000 and gap[e]==gap[u];assert ca[i,j,b]==(q['b'][u]-q['a'][e]-2 if s[i] else q['b'][e]-q['a'][u]-2);qa+=1
 for name,rq in reqs.items():
  for lat in [0,250]:scores.append(dict(month=m,policy=name,latency=lat,**a.score(q,gap,f,s,r,rq,lat)))
 own=reqs.get('reanchor_joint_memory',r);v,k,_=h.grade(q,gap,f,s,own);np.save(D/f'memory_{m}.npy',memory(d,own,v,k));np.savez_compressed(D/f'decisions_{m}.npz',**reqs);np.savez_compressed(D/f'models_{m}.npz',**models);(D/f'gates_{m}.json').write_text(json.dumps(gates,indent=2));pd.DataFrame(scores).to_csv(D/f'score_{m}.csv',index=False);pd.DataFrame(calrows).to_csv(D/f'cal_{m}.csv',index=False);pd.DataFrame(prrows).to_csv(D/f'prob_{m}.csv',index=False);names=[f'{x}_{m}.{ext}' for x,ext in [('memory','npy'),('decisions','npz'),('models','npz'),('gates','json'),('score','csv'),('cal','csv'),('prob','csv')]];(D/f'complete_{m}.json').write_text(json.dumps({'month':m,'cash_checks':qa,'files':{n:h.sha(D/n) for n in names}},indent=2));print(m,'completed',len(f),qa,{k:v for k,v in gates.items() if v<1e8},flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
