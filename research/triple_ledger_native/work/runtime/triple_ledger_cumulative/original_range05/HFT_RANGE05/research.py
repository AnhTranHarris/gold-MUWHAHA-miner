import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import pathlib,sys,hashlib,json
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;T=pathlib.Path('/tmp/range05');sys.path.insert(0,str(B/'HFT_RANGE03'));import menu as U;import models as M;import prepare05 as P
A=15;LAT=[0,250,1000];KINDS=['current','phase','bilateral'];rng=np.random.default_rng(50505)
# Fixed 64-dimensional signed random projection of 234 temporal deltas, plus direct short-path features.
PROJ=(rng.standard_normal((234,64))/np.sqrt(234)).astype('f4')

def load(m):
 a=U.load(m);p=T/f'lead{m}.npz';meta=json.loads((D/f'features_{m}.json').read_text());assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==meta['sha256']
 with np.load(p) as z:
  assert np.array_equal(z['f'],a['f']) and np.array_equal(z['ss'],a['ss']);a.update({k:z[k] for k in ['lead','slead','path','spath','co','sco']})
 a['cohort']=np.load(f'/tmp/range04/cohort{m}.npy');return a

def feat(a,s,kind,teacher=False):
 z=a['sz' if teacher else 'z'][:,s];v=a['sfast' if teacher else 'fast'];base=[z,np.tanh(v)]
 if not teacher:base.extend([(a['s']==s)[:,None],np.tanh(a['adv'])[:,None],np.eye(4,dtype='f4')[a['g']]])
 if kind!='current':
  l=a['slead' if teacher else 'lead'][:,s];h=np.tanh(l@PROJ);p=a['spath' if teacher else 'path'].reshape(-1,7,10).copy()
  if s:p[:,:,[0,1,6]]*=-1;p[:,:,[4,5]]=p[:,:,[5,4]]
  base.extend([h,h*h,np.tanh(p.reshape(-1,70))])
 if kind=='bilateral':
  v=a['sco' if teacher else 'co'].reshape(-1,6,2,6);v=v[:,:,([0,1] if s==0 else [1,0])];base.append(np.tanh(v.reshape(-1,72)))
 return np.ascontiguousarray(np.column_stack(base),'f4')

def labels(a,s):
 # Learn actual signed cash across delays, downside magnitude, and winning/high-profit probabilities independently.
 y=a['y'][:,s].astype('f4')/100;ref=a['ref'][:,None].astype('f4')/100;d=y-ref;w=y.min(2);r=ref.min(2);best=a['y'].min(3).reshape(len(y),30).argmax(1)
 return np.stack([d[:,:,0],d[:,:,1],d[:,:,2],d.min(2),np.minimum(y,0).min(2)-np.minimum(ref,0).min(2),w>0,w>=5,(best[:,None]==np.arange(A)+A*s)&(w>0),np.maximum(w,0),np.maximum(-w,0)],axis=2).astype('f4')

def solve(x,y,reg):return M.solve(x,y,reg)
def fit(hist,kind):
 c={};ids=[];td=[]
 for j,a in enumerate(hist):
  tr,ca=M.split(a);i=np.flatnonzero(tr&a['k'].all((1,2,3))&a['rk'].all(1));i=np.sort(np.random.default_rng(505+j).choice(i,min(16000,len(i)),replace=False));ids.append(i);td.append(np.flatnonzero(a['st']+32000<a['ts'][ca].min()))
 for s in [0,1]:
  x=np.concatenate([feat(a,s,kind)[i] for a,i in zip(hist,ids)]);y=np.concatenate([labels(a,s)[i] for a,i in zip(hist,ids)]).reshape(len(x),-1);c[f'b{s}']=solve(x,y,.045)
  # Independent source teacher for desirable same-side magnitude, NOT an unconditional probability.
  tx=np.concatenate([feat(a,s,kind,True)[i] for a,i in zip(hist,td)]);ty=np.concatenate([np.column_stack([a['ss'][i]==s,((a['ss'][i,None]==s)&(a['sv'][i,None]>=U.TARGET[None,:]))]) for a,i in zip(hist,td)]).astype('f4');c[f't{s}']=solve(tx,ty,.06)
 return c

def predict(a,c,kind):
 vv=[];tt=[]
 for s in [0,1]:
  vv.append((feat(a,s,kind)@c[f'b{s}']).reshape(-1,A,10))
  # same current observed features, excluding actual-only context columns for the teacher
  x=feat(a,s,kind);x=np.column_stack([x[:,:239],x[:,245:]]).astype('f4');t=np.clip(x@c[f't{s}'],0,1);tt.append(t[:,1:]+.25*t[:,:1])
 p=np.concatenate(vv,1);t=np.concatenate(tt,1);return p,t

def nominate(a,p,t,mode):
 if mode=='cash':u=p[:,:,3]
 elif mode=='economic':u=p[:,:,:3].min(2)+.8*p[:,:,4]+.12*p[:,:,7]
 elif mode=='teacher':u=p[:,:,:3].min(2)+.8*p[:,:,4]+.12*p[:,:,7]+.25*t
 elif mode=='competition':
  # Independent absolute positive/negative moments and risk-adjusted relative cash. Select direction/target jointly.
  u=.6*p[:,:,3]+.4*(np.maximum(p[:,:,8],0)-np.maximum(p[:,:,9],0)-np.mean(np.take_along_axis(p[:,:,8]-p[:,:,9],a['s'][:,None]*A,axis=1),axis=1)[:,None])+.65*p[:,:,4]+.25*t
 else:raise ValueError(mode)
 j=u.argmax(1);return j,u[np.arange(len(j)),j]

def cal(a,pr,strict=True):
 j,sc=pr;i=np.arange(len(j));y=a['y'][i,j//A,j%A];k=a['k'][i,j//A,j%A].all(1)&a['rk'].all(1);ref=a['ref'];delta=y-ref;ls=np.minimum(y,0)-np.minimum(ref,0);_,ca=M.split(a);tab=np.full((4,2),np.inf,'f4');rows=[]
 for g in range(4):
  for s in [0,1]:
   m=ca&k&(a['g']==g)&(a['s']==s);best=0
   for th in [0,.025,.05,.1,.2,.35,.5,.75,1,1.5,2,3,5]:
    z=m&(sc>th);nn=z.sum();d=delta[z].sum(0);l=ls[z].sum(0);tail=(y[z]>=500).sum(0)-(ref[z]>=500).sum(0);obj=d.min()
    if nn>=25 and obj>best and (not strict or ((l>=0).all() and (tail>=0).all())):best=obj;tab[g,s]=th
   rows.append(dict(group=g,side=s,support=int(m.sum()),threshold=float(tab[g,s]),cal_worst=int(best)))
 return tab,rows

def run(m):
 a=load(m);n=len(a['s']);i=np.arange(n);s=a['s'];fallback=(s.copy(),a['rq'].copy(),np.full(n,-1,'i2'));pol={'strict':fallback};z=np.load(B/'HFT_RANGE04/cohort/menu'/f'decisions_{m}.npz');tag='cohort_ledger_loss_preserve';assert np.array_equal(z['f'],a['f']);pol['range04']=tuple(z[tag+'_'+q] for q in ['side','request','nomination']);z.close();rows=[];dump={};fc=[]
 modes={'current':['cash','teacher'],'phase':['cash','teacher'],'bilateral':['cash','teacher','competition']}
 if m>1:
  old=load(m-1);hist=[load(j) if j!=m-1 else old for j in range(max(1,m-3),m)]
  for kind in KINDS:
   c=fit(hist,kind);p0,t0=predict(old,c,kind);p,t=predict(a,c,kind);known=a['k'].all((1,2,3))&a['rk'].all(1);lab=np.concatenate([labels(a,si) for si in [0,1]],1);fc.append(dict(month=m,kind=kind,n=int(known.sum()),robust_delta_mae=float(np.abs(p[known,:,3]-lab[known,:,3]).mean()),win_brier=float(((np.clip(p[known,:,5],0,1)-lab[known,:,5])**2).mean()),loss_delta_mae=float(np.abs(p[known,:,4]-lab[known,:,4]).mean())))
   for mode in modes[kind]:
    name=kind+'_'+mode;tab,rr=cal(old,nominate(old,p0,t0,mode),mode!='cash');j,sc=nominate(a,p,t,mode);use=sc>tab[a['g'],s];pol[name]=(np.where(use,j//A,s).astype('i1'),np.where(use,a['req'][i,j//A,j%A],a['rq']).astype('i4'),np.where(use,j,-1).astype('i2'));dump[name+'_threshold']=tab
    for row in rr:row.update(month=m,model=name);rows.append(row)
   for k,v in c.items():dump[kind+'_'+k]=v
   del p,p0,t,t0,lab
  np.savez_compressed(D/f'fit_{m}.npz',**dump);pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False);pd.DataFrame(fc).to_csv(D/f'forecast_{m}.csv',index=False)
 else:
  for kind in KINDS:
   for mode in modes[kind]:pol[kind+'_'+mode]=fallback
 U.D=D;U.grade(m,a,pol);files=[D/'menu'/f'{k}_{m}.{e}' for k,e in [('score','csv'),('decisions','npz'),('period','csv.gz'),('side','csv'),('qa','csv')]];(D/f'done_{m}.json').write_text(json.dumps({str(f.relative_to(D)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in files}));print('SEALED',m,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
