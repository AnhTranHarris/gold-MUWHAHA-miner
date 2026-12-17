from forensic import *
import lightgbm as lgb
from numba import njit
from sklearn.metrics import roc_auc_score

def marks(y,j):
 h=y['hit_ord'][:,:,j];s=y['stop_ord'][:,:,j-1] # j=1 target50 stop50, j=2 target100 stop100
 return np.where((h>0)&((s==0)|(h<s)),y['hit_price'][:,:,j],np.where((s>0)&((h==0)|(s<h)),y['stop_price'][:,:,j-1],y['mark']))/100.
def reward(y):return (.5*marks(y,1)+.5*marks(y,2))
def augment(x):return np.ascontiguousarray(x.reshape(-1,76))
def fit():
 xx=[];rr=[];cc=[]
 for m in range(1,10):
  a,x,y=load(m);_,tr,_,_=blocks(a,y);ix=np.flatnonzero(tr&(a[:,5]==0));xx.append(augment(x[ix]));rr.append(reward(y[ix]).ravel());cc.append(((y[ix]['first'][:,:,1]==1).astype('f4')*.5+(y[ix]['first'][:,:,2]==1)*.5).ravel())
 x=np.concatenate(xx);r=np.concatenate(rr);c=np.concatenate(cc);print('train',len(x),flush=True)
 cfg=dict(objective='regression',learning_rate=.065,num_leaves=15,max_bin=63,min_data_in_leaf=350,lambda_l2=18,verbosity=-1,num_threads=4,seed=4101,force_col_wise=True)
 for name,feat,target in [('control',x[:,70:],r),('clean',x,r),('prob',x,c)]:
  b=lgb.train(cfg,lgb.Dataset(feat,label=np.clip(target,-4,4)),num_boost_round=48);b.save_model(str(R/f'{name}.txt'));print('FIT',name,flush=True)
 (R/'fit.json').write_text(json.dumps({'training_direction_rows':len(x),'trees_per_model':48,'training_population':'union of native LN36–39 events; day modulo5 >=2; embargo; both directions'},indent=2))
def score():
 models={p.stem:lgb.Booster(model_file=str(p)) for p in R.glob('*.txt')};di=[]
 for m in range(1,10):
  a,x,y=load(m);good,tr,ca,dg=blocks(a,y);ix=np.flatnonzero(a[:,5]==0);z=np.empty((len(ix),2,3),'f4');xx=augment(x[ix]);
  for j,name in enumerate(['control','clean','prob']):z[:,:,j]=models[name].predict(xx[:,70:] if name=='control' else xx,num_threads=4).reshape(-1,2)
  np.save(W/f'pred{m:02}.npy',z)
  for bname,b in [('cal',ca),('diag',dg)]:
   j=np.flatnonzero(b[ix]);r=reward(y[ix[j]]);p=z[j];
   for k,name in enumerate(['control','clean','prob']):
    di.append(dict(month=m,block=bname,model=name,n=len(j),direction_acc=np.mean((p[:,0,k]>p[:,1,k])==(r[:,0]>r[:,1])),auc50=roc_auc_score((y[ix[j]]['first'][:,:,1]==1).ravel(),p[:,:,k].ravel()),reward_corr=np.corrcoef(r.ravel(),p[:,:,k].ravel())[0,1]))
 pd.DataFrame(di).to_csv(R/'discrimination.csv',index=False)
@njit(cache=True)
def admit(t,score,side,th):
 out=np.empty(len(t),np.int64);last=-10**18;n=0
 for j in range(len(t)):
  if side[j] and score[j]>=th and t[j]-last>=1500:out[n]=j;n+=1;last=t[j]
 return out[:n]
def choose(a,z,name):
 # Four models are correlated. Actual voting is retained as proposal provenance, not truth.
 n=len(z);a=a[:n]
 if name=='control':u=z[:,:,0]
 elif name=='clean':u=z[:,:,1]
 elif name=='prob':u=z[:,:,2]
 elif name=='blend':u=z[:,:,1]+.5*(z[:,:,2]-.4)
 else:raise ValueError(name)
 s=np.where(u[:,0]>=u[:,1],1,-1).astype('i4');return u.max(1),s

def grade(a,y,ix,s):
 valid,tr,ca,dg=blocks(a,y);rr=[]
 for bn,b in [('all',np.ones(len(a),bool)),('cal',(a[:,1]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)&(a[:,2]-a[:,1]<=2000)&(a[:,1]//DAY%5==0)),('diag',(a[:,1]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)&(a[:,2]-a[:,1]<=2000)&(a[:,1]//DAY%5==1))]:
  k=ix[b[ix]];g=k[valid[k]];d=s[g];j=(d<0).astype(int);v=y[g,j];rw=reward(y[g])[np.arange(len(g)),j];r50=marks(y[g],1)[np.arange(len(g)),j];r100=marks(y[g],2)[np.arange(len(g)),j];h=v['hit_age'][:,1];rr.append(dict(block=bn,proposals=len(k),eligible=len(g),first50=int((v['first'][:,1]==1).sum()),first100=int((v['first'][:,2]==1).sum()),fast50=int(((v['first'][:,1]==1)&(h>=0)&(h<=5000)).sum()),adverse50=int((v['first'][:,1]==-1).sum()),positive=int((v['mfe']>0).sum()),better=int((v['mfe']>v['opp_mfe']).sum()),sum30=int(v['mark'].sum()),summae=int(v['mae'].sum()),summfe=int(v['mfe'].sum()),sum50=float(r50.sum()),sum100=float(r100.sum()),sumreward=float(rw.sum())))
 return rr

def run():
 data=[];rows=[];settings={};target=0
 for m in range(1,10):
  a,x,y=load(m);z=np.load(W/f'pred{m:02}.npy');n=len(z);a=a[:n];y=y[:n];cal=(a[:,1]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)&(a[:,2]-a[:,1]<=2000)&(a[:,1]//DAY%5==0);target+=int((cal&(a[:,3]!=0)).sum());data.append((m,a,y,z,cal))
 print('cal_target',target,flush=True)
 def evaluate(name,config,select):
  settings[name]=config
  for m,a,y,z,cal in data:
   ix,s=select(a,z);rows.extend(dict(month=m,policy=name,**r) for r in grade(a,y,ix,s));
   if name in ('base','vote3','clean_1.0','blend_1.0','control_1.0','prob_1.0','clean_0.5','blend_0.5','flip_0.05','flip_0.1'):
    pd.DataFrame(dict(decision_time_msc=a[ix,1],fill_quote_ordinal=a[ix,0]+1,fill_time_msc=a[ix,2],side=s[ix])).to_csv(R/f'{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
 evaluate('base',{},lambda a,z:(np.flatnonzero(a[:,4]!=0),a[:,4]));evaluate('vote3',{},lambda a,z:(np.flatnonzero(a[:,3]!=0),a[:,3]))
 for name in ['control','clean','prob','blend']:
  for ratio in [1.,.5]:
   lo=-10.;hi=10.;cap=round(target*ratio)
   for _ in range(22):
    th=(lo+hi)/2;n=0
    for m,a,y,z,cal in data:
     p,s=choose(a,z,name);n+=int(cal[admit(a[:,1],p,s,th)].sum())
    if n>cap:lo=th
    else:hi=th
   def sel(a,z):
    p,s=choose(a,z,name);return admit(a[:,1],p,s,hi),s
   evaluate(f'{name}_{ratio}',{'threshold':hi,'target':cap},sel)
 for margin in [0.,.025,.05,.1]:
  def sel(a,z):
   s=a[:,3].copy();i=np.flatnonzero(s);p=z[:,:,1];d=np.where(s>0,p[:,1]-p[:,0],p[:,0]-p[:,1]);s[i[d[i]>margin]]*=-1;return i,s
  evaluate(f'flip_{margin}',{'margin':margin},sel)
 df=pd.DataFrame(rows);df.to_csv(R/'monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');n=g.eligible
 for k in ['first50','first100','fast50','adverse50','positive','better']:g[k+'_pct']=100*g[k]/n
 for k in ['30','mae','mfe']:g['mean'+k]=g['sum'+k]/n/100
 for k in ['50','100','reward']:g['mean'+k]=g['sum'+k]/n
 g.to_csv(R/'summary.csv');(R/'settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','first50_pct','first100_pct','fast50_pct','mean50','mean100','meanreward','mean30']].to_string(),flush=True)
if __name__=='__main__':{'fit':fit,'score':score,'run':run}[sys.argv[1]]()
