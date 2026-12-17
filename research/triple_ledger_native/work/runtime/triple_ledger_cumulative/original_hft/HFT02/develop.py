import os,sys,pathlib,ctypes as C,json,hashlib,time
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW='/tmp/ddei07raw')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HFT01'));import run as H
R=H.R;L=C.CDLL(str(D/'target.so'));P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
L.labels.argtypes=[P,I,P,P,I,P,P,P,P,P];L.policy.argtypes=[P,I,P,P,I,P,P,P,P,P,P,I,P]
A=11;LAT=[0,250,1000];F={'slow':np.r_[0:15,44:56,78:80,95:96],'fast':np.r_[0:16,16:44,56:80,80:96]}
POL={'slow_roll':('slow',0,0),'fast_roll':('fast',0,0),'fast_commit':('fast',0,1),'fast_matrix':('fast',1,0),'teacher_roll':('teacher',0,0),'teacher_matrix':('teacher',1,0),'teacher_renew':('teacher',0,2)}
def make(q,f,s,r,ix,label=True):
 z=H.extract(q,f[ix],s[ix],False);z['r']=r[ix];z['ix']=ix;n=len(z['x']);z['y']=np.zeros((n,A,3),'i2') if label else np.zeros((1,A,3),'i2');z['k']=np.zeros(z['y'].shape,'u1');z['z']=np.zeros((n,1),'u1');z['zk']=np.zeros((n,1),'u1');
 if label:L.labels(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(ix),ptr(z['off']),ptr(z['o']),ptr(z['y']),ptr(z['k']),ptr(z['rel']))
 return z

def base(x,kind):
 b=np.tanh(x[:,F['slow' if kind=='slow' else 'fast']]);return np.column_stack([np.ones(len(x),'f4'),b,b[:,:8]**2,b[:,0:1]*b[:,1:8]]).astype('f4')
def ridge(x,y):
 if len(x)<100:return np.zeros((x.shape[1],y.shape[1]),'f4')
 M=x.T@x;M.flat[::len(M)+1]+=max(10,len(x)*.004);return np.linalg.solve(M,x.T@y).astype('f4')
def groups(z):return 2*z['s'][z['i']]+(z['x'][:,0]>0)
def design(x,kind,g,teachers):
 X=base(x,kind)
 if kind=='teacher':X=np.column_stack([X,np.clip(X@teachers[g],0,1)]).astype('f4')
 return X

def train(q,z,src,cut):
 teachers={};models={};days=np.unique(q['t'][z['f']]//86400000);first=days[max(1,int(len(days)*.30))]*86400000
 final=R.grade(q,np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4'),src['f'],src['s'],src['r'],0)[0];i=src['i'];gx=groups(src);mask=(q['t'][src['f'][i]]<first-32000)&(src['o']<=src['r'][i])&(src['o']%4==1)
 for g in range(4):
  u=np.flatnonzero(mask&(gx==g));v=final[i[u]];teachers[g]=ridge(base(src['x'][u],'fast'),np.column_stack([v>=50,v>=100,v>=200,v>=300,v<=0]).astype('f4'))
 i=z['i'];gx=groups(z);mask=(q['t'][z['f'][i]]>=first)&(q['t'][z['f'][i]]<cut-32000)&(z['o']%4==1)
 for kind in ['slow','fast','teacher']:
  for g in range(4):
   u=np.flatnonzero(mask&(gx==g));X=design(z['x'][u],kind,g,teachers);Y=z['y'][u].astype('f4')/100;K=z['k'][u].astype(bool);d=Y[:,1:]-Y[:,:1];known=K[:,1:]&K[:,:1];co=np.zeros((X.shape[1],A-1,3,8),'f4')
   # Direct continuation gain and mutually comparable payoff threshold heads.
   for l in range(3):
    for a in range(A-1):
     good=known[:,a,l];v=d[good,a,l];ab=Y[good,a+1,l];t=np.column_stack([np.clip(v,-20,20),ab>=0,ab>=1,ab>=2,ab>=3,ab<=-.5,ab<=-1,np.clip(ab,-20,20)]).astype('f4');co[:,a,l]=ridge(X[good],t)
   cov=ridge(X,known.reshape(len(X),-1).astype('f4'));models[kind,g]=(co,cov)
 return teachers,models

def predict(z,teachers,models):
 n=len(z['x']);gr=groups(z);res={}
 for kind in ['slow','fast','teacher']:
  direct=np.full(n,-100,'f4');matrix=direct.copy();ad=np.ones(n,'i1');am=ad.copy()
  for g in range(4):
   ix=np.flatnonzero(gr==g);co,cov=models[kind,g]
   for j in range(0,len(ix),12000):
    u=ix[j:j+12000];X=design(z['x'][u],kind,g,teachers);p=(X@co.reshape(len(co),-1)).reshape(-1,A-1,3,8);k=(X@cov).reshape(-1,A-1,3);valid=k.min(2)>=.9;v=p[...,0].min(2);prob=np.clip(p[...,1:7],0,1);prob[...,:4]=np.minimum.accumulate(prob[...,:4],axis=-1);prob[...,4:]=np.minimum.accumulate(prob[...,4:],axis=-1)
    # Explicit absolute profit/negative cash distribution cooperation with direct delta.
    val=(.2*prob[...,0]+prob[...,1]+prob[...,2]+prob[...,3]-.5*prob[...,4]-.5*prob[...,5]);vv=(.8*p[...,0]+.2*(val-z['x'][u,0,None,None])).min(2)
    for sc,act,a0 in [(direct,ad,v),(matrix,am,vv)]:
     a0=np.where(valid,a0,-100);b=a0.argmax(1);sc[u]=a0[np.arange(len(u)),b];act[u]=b+1
  res[kind,0]=(direct,ad);res[kind,1]=(matrix,am)
 return res

def replay(q,z,pred,name,t):
 kind,mat,mode=POL[name];sc,act=pred[kind,mat];th=np.ascontiguousarray(np.broadcast_to(t,(4,)),'f4');out=np.full(len(z['f']),-1,'i4');L.policy(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(out),ptr(z['off']),ptr(z['o']),ptr(z['x']),ptr(sc),ptr(act),ptr(th),mode,ptr(out));return out

def sample(m,ci,n):
 p=np.random.default_rng(940201+m*10+ci).permutation(n);a=1800 if ci==0 else 1000 if ci==4 else 0;b=600 if ci==0 else 180;c=1800 if ci==0 else 450;return [np.sort(p[:a]),np.sort(p[a:a+b]),np.sort(p[a+b:a+b+c])]
def gap(q):return np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4')
def read(m,c,q,g):return R.source(m,q,g)[:3] if c=='source' else H.frozen(m,c,q)
def fitmonth(m):
 q=R.raw(m-1);g=gap(q);f,s,r=read(m-1,R.CF[0],q,g);z=make(q,f,s,r,sample(m-1,0,len(f))[0]);f,s,r=read(m-1,'source',q,g);src=make(q,f,s,r,sample(m-1,4,len(f))[0],False);days=np.unique(q['t'][z['f']]//86400000);cut=days[int(len(days)*.70)]*86400000;tc,co=train(q,z,src,cut);valid=H.subset(z,np.flatnonzero(q['t'][z['f']]>=cut));pred=predict(valid,tc,co);gate={};cal=[]
 for name in POL:
  best=-1e30
  for t in [-.20,-.10,0,.10]:
   rr=replay(q,valid,pred,name,t);ss=[H.score(q,g,valid,rr,l) for l in LAT];v=min(a['delta']-100*a['lost'] for a in ss);cal.append(dict(policy=name,threshold=t,worst=v,delta=ss[0]['delta'],n=len(rr)))
   if v>best:best=v;gate[name]=t
 np.savez_compressed(D/f'model_{m}.npz',**{f't_{k}':v for k,v in tc.items()},**{f'{k}_{g}_{i}':v for (k,g),ar in co.items() for i,v in enumerate(ar)});(D/f'gate_{m}.json').write_text(json.dumps(gate));pd.DataFrame(cal).to_csv(D/f'cal_{m}.csv',index=False);print('FIT',m,gate,flush=True)

def evalmonth(m,ci,kind):
 q=R.raw(m);g=gap(q);c=R.CF[ci];f,s,r=read(m,c,q,g);ix=sample(m,ci,len(f))[1 if kind=='initial' else 2];z=make(q,f,s,r,ix,True);rows=[];qa=[]
 # Independently verify prefix features & terminal contract fill for sample events.
 rng=np.random.default_rng(86);checks=0;prefix=0
 for i in rng.choice(len(ix),min(12,len(ix)),replace=False):
  lo,hi=z['off'][i:i+2];a=z['f'][i];side=z['s'][i]
  if hi==lo:continue
  for row in rng.choice(np.arange(lo,hi),min(3,hi-lo),replace=False):
   at=a+z['o'][row];zz=H.extract(q[:at+1],z['f'][i:i+1],z['s'][i:i+1],False);np.testing.assert_array_equal(zz['x'][-1],z['x'][row]);prefix+=96
   for l,lat in enumerate(LAT):
    v,k=R.grade(q,g,np.array([a],'i4'),np.array([side],'i1'),np.array([z['o'][row]],'i4'),lat);assert k[0]==bool(z['k'][row,0,l]);assert not k[0] or v[0]==z['y'][row,0,l];checks+=1
 with np.load(D/f'model_{m}.npz') as mod:tc={k:mod[f't_{k}'] for k in range(4)};co={(k,g):tuple(mod[f'{k}_{g}_{i}'] for i in range(2)) for k in ['slow','fast','teacher'] for g in range(4)}
 gate=json.loads((D/f'gate_{m}.json').read_text());pred=predict(z,tc,co);saved={'ix':ix};pol={'reference':z['r']};pol.update({name:replay(q,z,pred,name,gate[name]) for name in POL})
 for name,rr in pol.items():
  for lat in LAT:rows.append(dict(month=m,config=c,kind=kind,policy=name,lat=lat,**H.score(q,g,z,rr,lat)))
  saved[name]=rr
 pd.DataFrame(rows).to_csv(D/f'score_{m}_{ci}_{kind}.csv',index=False);np.savez_compressed(D/f'request_{m}_{ci}_{kind}.npz',**saved);pd.DataFrame([dict(month=m,config=c,kind=kind,n=len(ix),events=len(z['x']),prefix=prefix,checks=checks)]).to_csv(D/f'qa_{m}_{ci}_{kind}.csv',index=False);print('EVAL',m,ci,kind,len(ix),len(z['x']),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fitmonth(m) if sys.argv[2]=='fit' else evalmonth(m,int(sys.argv[2]),sys.argv[3])
