import os,sys,json,time
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
P=Path(__file__).resolve().parent;R=P/'results';W=Path('/tmp/ln38');sys.path.insert(0,str(P.parent/'LN36'))
from research import read,blocks,admit,match,grade,confirmed,DAY,U,DT,Q
import numpy as np,pandas as pd,lightgbm as lgb,numba as nb
from numpy.lib.format import open_memmap
# Direction-reflection: only antisymmetric features flip. No absolute time or side is changed.
SIGN_BASE=[*range(9),*[32+k*8+j for k in range(4) for j in (1,4,5)]]
SIGN_PATH=[k*10+j for k in range(6) for j in (0,1,2,5,6)]
SIGN_FLOW=[k*12+j for k in range(4) for j in (0,1,3,4,7)]+[48+2,48+4,48+5,48+7,48+8,48+9,48+11]
# Bid/ask sides are swapped under price reflection; exact symmetry on flow: swap Bid/Ask-specific fields then negate signed fields.
def sym(base,extra,side,kind):
 x=np.ascontiguousarray(np.column_stack((base,extra)),dtype='f4')
 if side<0:
  x[:,SIGN_BASE]*=-1
  if kind=='path':x[:,[64+j for j in SIGN_PATH]]*=-1
  else:
   for k in range(4):
    j=64+k*12
    for l,r in [(0,1),(3,4),(5,6)]:x[:,[j+l,j+r]]=x[:,[j+r,j+l]]
    x[:,[j+i for i in (0,1,3,4,7)]]*=-1
   j=64+48
   for l,r in [(0,1),(7,8)]:x[:,[j+l,j+r]]=x[:,[j+r,j+l]]
   x[:,[j+i for i in (2,4,5,7,8,9,11)]]*=-1
 return x

def loadpath(m,n):return np.memmap(W/f'base{m:02}.bin','f4','r',shape=(n,60))
def cfg(obj='regression'):return dict(objective=obj,learning_rate=.075,num_leaves=23,max_bin=63,min_data_in_leaf=180,lambda_l2=15,verbosity=-1,num_threads=4,seed=3801,force_col_wise=True)
def fit():
 rng=np.random.default_rng(3601);B=[];F=[];X=[];Y=[];counts=[]
 for m in range(1,10):
  a,f=read(m);p=loadpath(m,len(a));tr,_,_=blocks(a);ix=np.flatnonzero(tr&(rng.random(len(a))<.075)&np.isfinite(a['y'][:,0,3]));B.append(a['x'][ix]);F.append(f[ix]);X.append(p[ix]);Y.append(a['y'][ix]/100.);counts.append([m,len(ix)])
 b=np.concatenate(B);f=np.concatenate(F);x=np.concatenate(X);y=np.concatenate(Y);del B,F,X,Y;v=.6*y[:,:,3]+.4*y[:,:,5];target=np.clip(np.concatenate([v[:,0],v[:,1]]),-5,5)
 for name,ext in [('flow_sym',f),('path_sym',x)]:
  k=name.split('_')[0];a=np.concatenate([sym(b,ext,1,k),sym(b,ext,-1,k)]);md=lgb.train(cfg(),lgb.Dataset(a,label=target),num_boost_round=80);md.save_model(str(R/f'{name}.txt'));del a;print('FIT',name,len(target),flush=True)
 pd.DataFrame(counts,columns=['month','anchor_count']).to_csv(R/'training.csv',index=False)
 # Offline reference guide from exact prior-quote path, ledger direction vs opposite and random market anchors; not economic label.
 X=[];Y=[]
 for m in range(1,10):
  f=pd.read_csv(W/f'forensic{m:02}.csv');p=np.fromfile(W/f'fx{m:02}.bin','f4').reshape(-1,60);ok=(f.t//DAY%5>=2)&(f.t%DAY>=120000)&(f.fill%DAY<DAY-32000)&(f.fill-f.t<=2000);l=ok&(f.source=='ledger');r=ok&(f.source=='random');
  for side in [1,-1]:
   ix=np.flatnonzero(l|r);a=p[ix].copy();a[:,SIGN_PATH]*=side;X.append(a);Y.append((l.to_numpy()[ix]&(f.side.to_numpy()[ix]==side)).astype('i1'))
 x=np.concatenate(X);y=np.concatenate(Y);md=lgb.train(cfg('binary'),lgb.Dataset(x,label=y),num_boost_round=36);md.save_model(str(R/'guide.txt'));print('FIT guide',len(y),flush=True)

def score():
 mods=[lgb.Booster(model_file=str(R/f'{n}.txt')) for n in ['flow_sym','path_sym','guide']]
 for m in range(1,10):
  a,f=read(m);p=loadpath(m,len(a));z=open_memmap(W/f'score{m:02}.npy','w+',dtype='f4',shape=(len(a),6));
  for lo in range(0,len(a),100000):
   hi=min(lo+100000,len(a));b=a['x'][lo:hi];p0=p[lo:hi];f0=f[lo:hi]
   for k,side in enumerate([1,-1]):
    for j,kind,ext in [(0,'flow',f0),(1,'path',p0)]:z[lo:hi,2*j+k]=mods[j].predict(sym(b,ext,side,kind),num_threads=4)
    x=p0.copy();x[:,SIGN_PATH]*=side;z[lo:hi,4+k]=mods[2].predict(x,num_threads=4)
  z.flush();print('SCORE',m,len(a),flush=True)

@nb.njit(cache=True)
def policy(t,d,c,fast,flow,p,g,mode):
 out=np.empty(len(t),np.float32);side=np.empty(len(t),np.int8);prev=0.;last=-10**18
 for j in range(len(t)):
  dt=t[j]-last
  if dt>3000:prev=0.
  else:prev*=np.exp(-dt/1200.)
  v=.65*d[j]+.35*fast[j];sm=.75*v+.25*prev;agreement=1. if v*prev>0 else .75;cf=1. if sm*flow[j]>0 else .85;pv=sm*agreement*cf
  if mode==1 or mode==2:
   k=0 if mode==1 else 2;pv=.5*(g[j,k]-g[j,k+1]);cc=.5*(g[j,k]+g[j,k+1])
  elif mode==3 or mode==4:
   w=.25 if mode==3 else .5;pv=(1-w)*pv+w*.5*(g[j,2]-g[j,3]);cc=(1-w)*c[j]+w*.5*(g[j,2]+g[j,3])
  elif mode==5: # Reference guide directional contrast only, no hard admission requirement
   pv+=.25*(g[j,4]-g[j,5]);cc=c[j]
  elif mode==6: # forensic pullback/reclaim: opposing 8s position, recent 250ms/1s recovery, normalized by range
   short=p[j,0]+.5*p[j,10];pull=-p[j,31]-.5*p[j,32];dv=short/(.15+p[j,13]);adj=.12*np.tanh(pull)*np.tanh(abs(dv))*np.sign(dv) if pull*dv>0 else 0.;pv+=adj;cc=c[j]
  else:cc=c[j]
  out[j]=cc+abs(pv);side[j]=1 if pv>=0 else -1;prev=sm;last=t[j]
 return out,side
NAMES=['ln36','flow_sym','path_sym','blend25','blend50','ledger_guide','reclaim']
def evaluate():
 A=[];cap=55635
 for m in range(1,10):
  a,f=read(m);p=loadpath(m,len(a));g=np.load(W/f'score{m:02}.npy',mmap_mode='r');z=np.load(f'/tmp/ln36/score{m:02}.npy',mmap_mode='r');t=np.ascontiguousarray(a['t']);_,ca,di=blocks(a);r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');raw=[policy(t,z[:,2],z[:,3],z[:,4],f[:,59],p,g,k) for k in range(len(NAMES))];A.append((m,a,t,ca,di,rt,rs,ids,raw))
 rows=[];settings={}
 for k,name in enumerate(NAMES):
  lo=-3.;hi=3.
  for _ in range(20):
   th=(lo+hi)/2;n=sum(int(ca[admit(t,raw[k][0],th,1500)].sum()) for m,a,t,ca,di,rt,rs,ids,raw in A);lo,hi=(th,hi) if n>cap else (lo,th)
  if name=='ln36':hi=-0.15332501384136776
  settings[name]=dict(threshold=hi,mode=k)
  for m,a,t,ca,di,rt,rs,ids,raw in A:
   sc,s=raw[k];ix=admit(t,sc,hi,1500)
   for block,mask,bnum in [('all',None,-1),('cal',ca,0),('diag',di,1)]:
    j=ix if mask is None else ix[mask[ix]];rm=np.ones(len(rt),bool) if bnum<0 else ((rt//DAY%5==bnum)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));rows.append(dict(month=m,block=block,policy=name,reference=int(rm.sum()),**grade(a,j,s[j],rt[rm],rs[rm],ids[rm])))
  print('EVAL',name,hi,flush=True)
 df=pd.DataFrame(rows);df.to_csv(R/'monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g.to_csv(R/'summary.csv');print(g[['proposals','matches','mean30','meanbar','combined']].to_string(),flush=True)
 cal=g.xs('cal',level='block');sel=cal.drop('ln36').combined.idxmax();settings['selected']=str(sel);(R/'settings.json').write_text(json.dumps(settings,indent=2));print('SELECTED',sel,flush=True)
if __name__=='__main__':
 for c in sys.argv[1:]:{'fit':fit,'score':score,'eval':evaluate}[c]()
