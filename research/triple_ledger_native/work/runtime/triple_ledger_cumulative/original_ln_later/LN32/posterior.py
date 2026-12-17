"""Cross-fitted retrospective adjudicator. Targets are only offline fitting labels.
At decision t, only shadow outcomes with ready <= t may influence state.
"""
from fit import *
import numba as nb
RAW=np.dtype([('entry','<i8'),('ready','<i8'),('b','<i4'),('a','<i4'),('end','<f4',(2,)),('mfe','<f4',(2,)),('mae','<f4',(2,)),('u','<f4',(2,))]);assert RAW.itemsize==56
TAG=os.environ.get("LN32_TAG",""); HORIZONS=(.5,1.5,3) if TAG else (3,8,20); WINDOWS=(5000,30000) if TAG else (15000,120000)

def adjud_features(t,p,r,h,d):
 # These features are available only when the shadow matures. No current or future reference history.
 return np.column_stack([p[:,d],p[:,1-d],r['end'][:,d],r['mfe'][:,d],r['mae'][:,d],r['u'][:,d],r['a']-r['b'],r['ready']-r['entry'],np.full(len(t),h),np.full(len(t),d),np.sin(2*np.pi*(t%60000)/60000),np.cos(2*np.pi*(t%60000)/60000)]).astype('f4')

def train():
 rng=np.random.default_rng(3232); X=[[],[]];Y=[[],[]];WS=[[],[]]
 for m in range(5,10):
  z=np.load(U/f'meta{m:02}.npz');t,p,y,c=[z[k] for k in ('t','base','ys','cal')];raw=np.memmap(W/f'raw{TAG}{m:02}.bin',RAW,'r',shape=(len(t),3));day=t//DAY;validday=(t%DAY>=140000)&(t%DAY<DAY-140000)
  for h in range(3):
   r=raw[:,h]
   for d in range(2):
    prob=np.where(y[:,d],.45,.07);sel=(~c)&validday&(r['ready']>0)&(rng.random(len(t))<prob);x=adjud_features(t,p,r,h,d)
    for k in range(2):
     ix=sel&(day%2==k);X[k].append(x[ix]);Y[k].append(y[ix,d]);WS[k].append(1/prob[ix]);
 models=[]
 for k in range(2):
  x=np.concatenate(X[k]);y=np.concatenate(Y[k]);w=np.concatenate(WS[k]);mo=lgb.train(dict(cfg,num_leaves=48,seed=3232+k),lgb.Dataset(x,label=y,weight=w),num_boost_round=40);mo.save_model(str(R/f'adjudicator{TAG}_fold{k}.txt'));models.append(mo);print('adjudicator',k,len(x),flush=True)
 return models

@nb.njit(cache=True)
def state(t,p,entry,ready,price,values,posterior,bid,ask,w0,w1):
 # One maximum deque per horizon, maturity-age window and side.
 # Output 10 fields per hypothesis: valid, age, posterior, initial score,
 # opposite score, terminal return, MFE, MAE, current mark, utility.
 n=len(t);out=np.zeros((n,120),np.float32)
 for h in range(3):
  for w in range(2):
   horizon=w0 if w==0 else w1
   for d in range(2):
    dq=np.empty(n,np.int32);lo=hi=j=0;col=((h*2+w)*2+d)*10
    for i in range(n):
     while j<n:
      if ready[j,h]==0:j+=1;continue
      if ready[j,h]>t[i]:break
      v=posterior[j,h,d]
      while hi>lo and posterior[dq[hi-1],h,d]<=v:hi-=1
      dq[hi]=j;hi+=1;j+=1
     while lo<hi and ready[dq[lo],h]<t[i]-horizon:lo+=1
     if lo==hi:continue
     k=dq[lo];out[i,col]=1;out[i,col+1]=np.log1p(t[i]-entry[k,h]);out[i,col+2]=posterior[k,h,d];out[i,col+3]=p[k,d];out[i,col+4]=p[k,1-d]
     for a in range(3):out[i,col+5+a]=min(2000.,max(-2000.,values[k,h,a,d]))
     out[i,col+8]=min(2000.,max(-2000.,bid[i]-price[k,h,1] if d==0 else price[k,h,0]-ask[i]));out[i,col+9]=min(2000.,max(-2000.,values[k,h,3,d]))
 return out

def generate(models):
 metrics=[]
 for m in range(5,10):
  z=np.load(U/f'meta{m:02}.npz');t,p,y,c=[z[k] for k in ('t','base','ys','cal')];raw=np.memmap(W/f'raw{TAG}{m:02}.bin',RAW,'r',shape=(len(t),3));pv=np.zeros((len(t),3,2),'f4');cv=pv.copy();days=t//DAY;fold=days%2
  for h in range(3):
   for d in range(2):
    x=adjud_features(t,p,raw[:,h],h,d);a,b=[mo.predict(x,num_threads=4).astype('f4') for mo in models];v=(a+b)*.5;pv[:,h,d]=v;cv[:,h,d]=np.where(c,v,np.where(fold==0,b,a));sel=c&(raw[:,h]['ready']>0);metrics.append(dict(month=m,horizon=HORIZONS[h],side=d,cal_auc=roc_auc_score(y[sel,d],v[sel]),pre_auc=roc_auc_score(y[sel,d],p[sel,d])))
  q=np.memmap(Q/f'month{m:02}.bin',DT,'r');i=np.searchsorted(q['t'],t,side='right')-1;bid=q['b'][i];ask=q['a'][i];entry=np.ascontiguousarray(raw['entry']);ready=np.ascontiguousarray(raw['ready']);price=np.stack([raw['b'],raw['a']],axis=-1);vals=np.stack([raw[k] for k in ('end','mfe','mae','u')],axis=2)
  for name,v in [('postfit',cv),('postfeat',pv)]:
   f=state(t,p,entry,ready,price,vals,v,bid,ask,*WINDOWS);np.save(W/f'{name}{TAG}{m:02}.npy',f);del f
  np.save(W/f'postscore{TAG}{m:02}.npy',pv);print('posterior state',m,len(t),flush=True)
 pd.DataFrame(metrics).to_csv(R/f'adjudicator{TAG}_auc.csv',index=False)
if __name__=='__main__':generate(train())
