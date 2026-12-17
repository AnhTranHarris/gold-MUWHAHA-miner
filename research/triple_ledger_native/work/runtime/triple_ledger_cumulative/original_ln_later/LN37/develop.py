import os,sys,json,time
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
P=Path(__file__).resolve().parent; R=P/'results'; W=Path('/tmp/ln37');sys.path.insert(0,str(P.parent/'LN36'))
from research import read,blocks,features,admit,match,grade,confirmed,DAY,U,DT,Q
import numpy as np,pandas as pd,lightgbm as lgb,numba as nb
from numpy.lib.format import open_memmap

def data(m):
 a,f=read(m);i=np.memmap(W/f'imp{m:02}.bin','f4','r',shape=(len(a),36));z=np.load(f'/tmp/ln36/score{m:02}.npy',mmap_mode='r');return a,f,i,z

def xmat(a,f,i,ix):return np.ascontiguousarray(np.column_stack((features(a,f,ix),i[ix])),dtype='f4')

def fit():
 rng=np.random.default_rng(3701);X=[];Y=[];Z=[];counts=[]
 for m in range(1,10):
  a,f,i,z=data(m);tr,_,_=blocks(a);ix=np.flatnonzero(tr&(rng.random(len(a))<.065)&np.isfinite(a['y'][:,0,3]));X.append(xmat(a,f,i,ix));Y.append(a['y'][ix]/100);Z.append(z[ix]);counts.append([m,len(ix)])
 x=np.concatenate(X);y=np.concatenate(Y);z=np.concatenate(Z);del X,Y,Z
 v=.6*y[:,:,3]+.4*y[:,:,5];d=(v[:,0]-v[:,1])/2;c=v.mean(1);early=(y[:,0,1]-y[:,1,1])/2
 cfg=dict(objective='regression',learning_rate=.065,num_leaves=23,max_bin=63,min_data_in_leaf=220,lambda_l2=15,verbosity=-1,num_threads=4,seed=3701,force_col_wise=True)
 for name,target,n in [('imp_d',d,56),('imp_c',c,32),('imp_fast',early,40)]:
  st=time.monotonic();md=lgb.train(cfg,lgb.Dataset(x,label=np.clip(target,-5,5)),num_boost_round=n);md.save_model(str(R/f'{name}.txt'));print('FIT',name,len(x),round(time.monotonic()-st,2),flush=True)
 pd.DataFrame(counts,columns=['month','fit_rows']).to_csv(R/'training.csv',index=False)

def score():
 models=[lgb.Booster(model_file=str(R/f'{n}.txt')) for n in ['imp_d','imp_c','imp_fast']]
 for m in range(1,10):
  a,f,i,z=data(m);out=open_memmap(W/f'pred{m:02}.npy',mode='w+',dtype='f4',shape=(len(a),3));st=time.monotonic()
  for lo in range(0,len(a),100000):
   hi=min(lo+100000,len(a));x=xmat(a,f,i,slice(lo,hi));
   for k,md in enumerate(models):out[lo:hi,k]=md.predict(x,num_threads=4)
  out.flush();print('SCORE',m,len(a),round(time.monotonic()-st,2),flush=True)

@nb.njit(cache=True)
def policy(t,d,c,fast,flow,imp,mode):
 # integrate existing forecast with causal impulse extension and failure. No future quote.
 out=np.empty(len(t),np.float32);side=np.empty(len(t),np.int8);prev=0.;last=-10**18
 for j in range(len(t)):
  dt=t[j]-last
  if dt>3000:prev=0.
  else:prev*=np.exp(-dt/1200.)
  v=.65*d[j]+.35*fast[j];sm=.75*v+.25*prev
  agreement=1. if v*prev>0 else .75;g=1. if sm*flow[j]>0 else .85
  # use middle-scale leg and micro-scale reversal, no hard gate
  mid=imp[j,12];micro=imp[j,0];ret=imp[j,15];eff=imp[j,18];age=imp[j,17]
  cont=(mid*sm>0 and micro*sm>0 and ret<.33 and eff>.25)
  fail=(mid*sm>0 and (ret>.45 or micro*sm<0))
  if mode==1: g*=1.18 if cont else (.72 if fail else 1.)
  elif mode==2: g*=1.12 if cont else (.8 if fail else 1.);g*=.85 if age>8. and ret>.3 else 1.
  out[j]=c[j]+abs(sm)*agreement*g;side[j]=1 if sm>=0 else -1;prev=sm;last=t[j]
 return out,side

def evaluate():
 names=['ln36','rule','rule2','impulse','blend25','blend50','blend75','blend50_rule','blend50_rule2']; A=[];cap=55635
 for m in range(1,10):
  a,f,i,z=data(m);p=np.load(W/f'pred{m:02}.npy',mmap_mode='r');t=np.ascontiguousarray(a['t']);_,ca,di=blocks(a);r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');raw=[]
  for w,rule in [(0,0),(0,1),(0,2),(1,0),(.25,0),(.5,0),(.75,0),(.5,1),(.5,2)]:
   d=(1-w)*z[:,2]+w*p[:,0];c=(1-w)*z[:,3]+w*p[:,1];fast=(1-w)*z[:,4]+w*p[:,2];raw.append(policy(t,d,c,fast,f[:,59],i,rule))
  A.append((m,a,t,ca,di,rt,rs,ids,raw))
 rr=[];settings={}
 for k,name in enumerate(names):
  lo=-3.;hi=3.
  for _ in range(18):
   th=(lo+hi)/2;n=sum(int(ca[admit(t,raw[k][0],th,1500)].sum()) for m,a,t,ca,di,rt,rs,ids,raw in A);lo,hi=(th,hi) if n>cap else (lo,th)
  if name=='ln36':hi=-0.15332501384136776
  settings[name]={'threshold':hi,'calibration_target':cap}
  for m,a,t,ca,di,rt,rs,ids,raw in A:
   sc,side=raw[k];ix=admit(t,sc,hi,1500)
   for block,mask,bnum in [('all',None,-1),('cal',ca,0),('diag',di,1)]:
    j=ix if mask is None else ix[mask[ix]];rm=np.ones(len(rt),bool) if bnum<0 else ((rt//DAY%5==bnum)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));rr.append(dict(month=m,policy=name,block=block,reference=int(rm.sum()),**grade(a,j,side[j],rt[rm],rs[rm],ids[rm])))
  print('EVAL',name,hi,flush=True)
 df=pd.DataFrame(rr);df.to_csv(R/'monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g['precision']=g.matches/g.proposals;g['recall']=g.matches/g.reference;g.to_csv(R/'summary.csv');print(g[['proposals','matches','mean30','meanbar','combined']].to_string(),flush=True)
 cal=g.xs('cal',level='block');best=cal.drop('ln36').combined.idxmax();settings['selected']=str(best);(R/'settings.json').write_text(json.dumps(settings,indent=2));print('SELECTED',best,flush=True)
 for name in ['ln36',best]:
  k=names.index(name)
  for m,a,t,ca,di,rt,rs,ids,raw in A:
   sc,s=raw[k];ix=admit(t,sc,settings[name]['threshold'],1500);mp=match(a['fill'][ix],s[ix],rt,rs);v=a['y'][ix,(s[ix]<0).astype('i4')];pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=a['fill'][ix],side=s[ix],score=sc[ix],target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3],barrier_cents=v[:,5])).to_csv(R/f'{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
if __name__=='__main__':
 for c in sys.argv[1:]:{'fit':fit,'score':score,'eval':evaluate}[c]()
