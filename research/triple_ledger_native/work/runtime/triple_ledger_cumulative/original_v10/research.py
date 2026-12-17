"""Four widened evidence families. Offline previous-month fitting; labels only mature at fill+32s."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='2'
import sys,ctypes as C,hashlib,zipfile,io
from pathlib import Path
import numpy as np,pandas as pd
from scipy.linalg import solve
from numba import njit
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl10');V9=O.parent/'AOVL30_v9';sys.path.insert(0,str(O.parent/'AOVL30_v8'))
from fit import data,R,U,P,T as V8
V9T=Path('/tmp/aovl9')
LIB=C.CDLL(str(T/'router.so'));F=LIB.route10;F.restype=C.c_int;F.argtypes=[C.c_int]+[C.c_void_p]*8+[C.c_double,C.c_int,C.c_void_p]
NAMES=['R36_tail','R36_cash','R37_capacity','R38_location','R39_joint','R39_adaptive','R39_capacity_location','R39_matched','R39_broad']
TYPES=[0,1,2,3,4,5,6,7,5]
@njit(cache=True)
def neighbors(dt,y,valid):
 n=len(dt);target=np.zeros((n,3),np.float32);density=np.zeros((n,4),np.float32);l=0;l2=0
 for i in range(n):
  while l<i and dt[l]<dt[i]-30000:l+=1
  while l2<i and dt[l2]<dt[i]-5000:l2+=1
  density[i,0]=np.log1p(i-l)/5;density[i,1]=np.log1p(i-l2)/4;density[i,2]=np.log1p(dt[i]-dt[i-1])/10 if i else 0.;density[i,3]=np.log1p(dt[i]-dt[l])/12
  # Offline teaching only. Best competing opportunity in next 30 seconds; same-side local dominance in next 5s.
  mx=0.;b0=0.;b1=0.;j=i+1
  while j<n and dt[j]<=dt[i]+30000:
   if valid[j]:
    mx=max(mx,float(max(y[j,0],y[j,1])))
    if dt[j]<=dt[i]+5000:b0=max(b0,float(y[j,0]));b1=max(b1,float(y[j,1]))
   j+=1
  target[i,0]=np.arcsinh(mx/100.);target[i,1]=np.arcsinh(y[i,0]/100.)-np.arcsinh(b0/100.);target[i,2]=np.arcsinh(y[i,1]/100.)-np.arcsinh(b1/100.)
 return density,target

def unpack(z,name):
 n=int(z['n']);ch=np.unpackbits(z[name+'_chosen'])[:n];se=np.unpackbits(z[name+'_sell'])[:n];assert not np.any(se>ch);return np.where(ch,se,-1).astype('i1')
def load(m,mode):
 a,b,s,x=data(m,mode);n=len(a);new=np.memmap(T/f'm{m}.feat','f4','r').reshape(n,60);v9=np.memmap(V9T/f'm{m}.feat','f4','r').reshape(n,64);lab=np.memmap(T/f'm{m}.label','i4','r').reshape(n,2,6)
 density,ct=neighbors(a['dt'].copy(),a['y'].copy(),a['valid'].copy());q=np.tanh(np.column_stack([x[:,::3],x[:,-19:],new,v9[:,::2],density]).astype('f4'));z=np.column_stack([np.ones(n,'f4'),q,q*q,q[:,-36:]*q[:,[-35]]]).astype('f4');del x,q
 # Parent full signed score applies at every candidate, including WAITs; executed direction is authoritative at parent entries.
 base=np.where(b['side']>=0,b['side'],b['score']>0).astype('i1');return a,b,base,z,lab,ct

def ptr(x):return C.c_void_p(x.ctypes.data)
def route(a,base,parent,xx,th,typ):
 arr=[np.ascontiguousarray(x) for x in (a['dt'],a['t'],a['group'],base,parent,xx,a['y'],a['valid'])];out=np.empty(len(a),'i1');n=F(len(a),*(ptr(x) for x in arr),float(th),typ,ptr(out));assert n>=0 and n==int((out>=0).sum());return out

def fit(G,H):return solve(G+np.eye(len(G))*900.,H,assume_a='pos').astype('f4')
def scores(a,b,base,z,coef):
 w,wa,wv=coef;n=len(a);p=(z@w[:,:16]).reshape(n,2,8);g=z@w[:,16:];p[:,:,:3]=np.minimum.accumulate(np.clip(p[:,:,:3],0,1),axis=2);p[:,:,3:5]=np.clip(p[:,:,3:5],0,1);p[:,:,5]=np.clip(p[:,:,5],0,1);p[:,:,7]=np.clip(p[:,:,7],0,1)
 actual=(z@wa).reshape(n,2,2);virtual=z@wv;op=a['p'][:,1:3];pr=p[:,:,0];
 # Tail score: exceedance, time-average economic depth, longest episode and adverse exposure before peak.
 tail=.35*pr+.20*p[:,:,1]+.15*p[:,:,2]+.12*p[:,:,3]+.10*p[:,:,4]+.08*p[:,:,5]
 cash=.30*pr+.20*p[:,:,1]+.16*p[:,:,2]+.16*p[:,:,3]+.12*np.tanh(p[:,:,6])+.06*p[:,:,7]
 adv=.5*(pr[:,1]-pr[:,0])+.25*np.tanh(p[:,1,6]-p[:,0,6])+.15*(actual[:,1,0]-actual[:,0,0])+.10*(virtual[:,1]-virtual[:,0]);d=.70*np.tanh(b['score']*3)+.30*adv
 # Distinct opportunity score families; direction changed only for joint mechanisms.
 packs=[]
 for k in range(len(NAMES)):
  val=tail if k in (0,2,3) else cash if k==1 else .50*tail+.35*cash+.15*np.clip(actual[:,:,0],0,1)
  weight=.25 if k==8 else .32
  sc=(1-weight)*op+weight*val
  xx=np.column_stack([sc,pr,d,np.tanh(np.maximum(0,g[:,0])),np.tanh(g[:,1:3])]).astype('f4');packs.append(xx)
 return packs

def calibrate(a,base,parent,xx,typ,target):
 if typ==7:return 0.
 lo=float(xx[:,:2].min())-.5;hi=float(xx[:,:2].max())+.5;best=(10**9,hi)
 for _ in range(15):
  th=(lo+hi)/2;out=route(a,base,parent,xx,th,typ);n=int((out>=0).sum());err=abs(n-target)
  if err<best[0]:best=(err,th)
  if n>target:lo=th
  else:hi=th
 return best[1]

def grade(a,o,lab):
 ix=np.flatnonzero(o>=0);s=o[ix];valid=a['valid'][ix]>0;y=a['y'][ix,s];v=y[valid];l=lab[ix,s][valid];r=dict(trades=len(ix),strict=int(valid.sum()),unknown=int((~valid).sum()),wins=int((v>0).sum()),losses=int((v<0).sum()),breakeven=int((v==0).sum()),gross_profit_cents=int(v[v>0].sum(dtype='i8')),gross_loss_cents=int(v[v<0].sum(dtype='i8')),net_cents=int(v.sum(dtype='i8')),wins20=int((v>20).sum()),net20=int((v-20).sum(dtype='i8')),prepeak_adverse_cents=int(l[:,1].sum(dtype='i8')),positive_episode_ms=int(l[:,2].sum(dtype='i8')),excess_area_cents=int(l[:,4].sum(dtype='i8')),active_days=len(np.unique(a['t'][ix]//86400000)))
 for k,name in enumerate(['buy','sell']):mask=s==k;z=y[mask&valid];r[name+'_trades']=int(mask.sum());r[name+'_wins']=int((z>0).sum());r[name+'_net_cents']=int(z.sum(dtype='i8'))
 return r

def run(mode):
 rng=np.random.default_rng(1000+mode);G=H=None;AG=[];AH=[];VG=VH=None;prev=None;records=[];qa=[];cal=[];paired=[];training=[];seen=actual_seen=perfect_seen=0
 for m in range(1,10):
  a,b,base,z,lab,ct=load(m,mode);n,D=z.shape;parent=b['side'].astype('i1');valid=a['valid']>0
  if G is None:G=np.zeros((D,D));H=np.zeros((D,19));AG=[np.zeros((D,D)) for _ in range(2)];AH=[np.zeros((D,2)) for _ in range(2)];VG=np.zeros((D,D));VH=np.zeros((D,2))
  coef=(fit(G,H),np.column_stack([fit(AG[k],AH[k]) for k in range(2)]),fit(VG,VH));np.savez_compressed(O/f'coeff_{mode}_{m}.npz',native=coef[0],actual=coef[1],perfect=coef[2]);xx=scores(a,b,base,z,coef);arr={'parent':parent}
  # Compare exact sealed v9 streams, not loose CSVs.
  with zipfile.ZipFile(O.parent/'AOVL30_v9_economic_resilience_research.zip') as arc:
   with np.load(io.BytesIO(arc.read(f'AOVL30_v9/decisions_{mode}_{m}.npz')),allow_pickle=False) as f:
    assert np.array_equal(parent,unpack(f,'parent'))
    for nm in ['R29_expert_reliable','R31_rank_parent','R32_cash','R34_broad']:arr[nm]=unpack(f,nm)
   with np.load(io.BytesIO(arc.read(f'AOVL30_v9/adaptive_decisions_{mode}_{m}.npz')),allow_pickle=False) as f:arr['R35_margin']=unpack(f,'R35_margin_memory')
  if prev is not None:pa,pb,ps,pz,pp=prev;px=scores(pa,pb,ps,pz,coef)
  for k,nm in enumerate(NAMES):
   typ=TYPES[k];th=np.nan
   if prev is None:o=parent.copy()
   else:
    th=calibrate(pa,ps,pp,px[k],typ,int((pp>=0).sum()*(1.025 if k==8 else 1.)));o=route(a,base,parent,xx[k],th,typ)
    if m in (2,5,9):
     cap=4000;aa=a[:cap].copy();aa['y'][aa['t']+32000>aa['dt'][-1]]=999999;sh=route(aa,base[:cap],parent[:cap],xx[k][:cap],th,typ);assert np.array_equal(sh,o[:cap]);qa.append(dict(schedule=mode,month=m,model=nm,prefix_comparisons=cap))
   arr[nm]=o;cal.append(dict(schedule=mode,month=m,model=nm,threshold=th,prior_native=seen,prior_actual=actual_seen,prior_perfect=perfect_seen,trades=int((o>=0).sum())))
  for nm,o in arr.items():
   r=grade(a,o,lab);r.update(schedule=mode,month=m,model=nm,new=int(((o>=0)&(parent<0)).sum()),removed=int(((parent>=0)&(o<0)).sum()));records.append(r)
   ix=np.flatnonzero(valid&(o>=0)&(parent>=0));v=a['y'][ix,o[ix]];p=a['y'][ix,parent[ix]];paired.append(dict(schedule=mode,month=m,model=nm,matched=len(ix),rescued=int(((v>0)&(p<=0)).sum()),damaged=int(((v<=0)&(p>0)).sum()),matched_delta_cents=int((v-p).sum(dtype='i8'))))
  out={};
  for nm,o in arr.items():out[nm+'_chosen']=np.packbits(o>=0);out[nm+'_sell']=np.packbits(o==1)
  np.savez_compressed(O/f'decisions_{mode}_{m}.npz',n=n,**out)
  # End-of-month training, 62s embargo to mature 30s competing labels plus their 30s outcomes.
  elig=valid&(a['t']+62000<a['dt'][-1]);ix=np.flatnonzero(elig);i=np.sort(rng.choice(ix,min(16000,len(ix)),replace=False));Y=a['y'][i];L=lab[i];target=np.stack([(Y>0),(Y>20),(Y>100),np.tanh(L[:,:,4]/100.),L[:,:,2]/30000.,np.exp(np.minimum(0,L[:,:,1])/100.),np.arcsinh(Y/100.),np.tanh(L[:,:,3]/100.)],axis=2).reshape(-1,16);target=np.column_stack([target,ct[i]]);A=z[i].astype('f8');G+=A.T@A;H+=A.T@target;seen+=len(i)
  # Actual book: observed parent-selected side only. Perfect book: only unique profitable best side on executed locations.
  k=np.flatnonzero(elig&(parent>=0));k=np.sort(rng.choice(k,min(16000,len(k)),replace=False));Y=a['y'][k];s=parent[k];best=Y.argmax(1);good=(Y.max(1)>0)&(Y[:,0]!=Y[:,1]);
  for j in (0,1):
   ii=k[s==j];A=z[ii].astype('f8');v=a['y'][ii,j];AG[j]+=A.T@A;AH[j]+=A.T@np.column_stack([v>0,np.arcsinh(v/100.)]);
  A=z[k[good]].astype('f8');VG+=A.T@A;VH+=A.T@np.column_stack([best[good]==0,best[good]==1]);actual_seen+=len(k);perfect_seen+=int(good.sum());training.append(dict(schedule=mode,month=m,native_rows=len(i),actual_rows=len(k),perfect_rows=int(good.sum()),dimension=D));prev=(a,b,base,z,parent)
  pd.DataFrame(records).to_csv(O/f'monthly_{mode}.csv',index=False);pd.DataFrame(qa).to_csv(O/f'qa_{mode}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'calibration_{mode}.csv',index=False);pd.DataFrame(paired).to_csv(O/f'paired_{mode}.csv',index=False);pd.DataFrame(training).to_csv(O/f'training_{mode}.csv',index=False);print(mode,m,n,'trained',seen,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
