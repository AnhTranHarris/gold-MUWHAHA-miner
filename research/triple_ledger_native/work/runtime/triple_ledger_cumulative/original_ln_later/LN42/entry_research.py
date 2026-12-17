import os,sys,json,hashlib,zipfile
from pathlib import Path
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd,lightgbm as lgb
from sklearn.metrics import roc_auc_score
from numba import njit
P=Path(__file__).resolve().parent;R=P/'results';W=Path('/tmp/ln42');ROOT=P.parent
sys.path.insert(0,str(ROOT/'LN41'))
from forensic import load,blocks
from develop import reward,grade,admit
DAY=86400000

def targets(y,x,fillspread):
 # immediate spread is an adverse crossing at time zero
 hit=y['hit_age'][:,:,1];stop=y['stop_age'][:,:,0];spread=np.repeat((fillspread>=50)[:,None],2,axis=1)
 good=(hit>=0)&((stop<0)|(y['hit_ord'][:,:,1]<y['stop_ord'][:,:,0]))&~spread
 bad=spread|((stop>=0)&((hit<0)|(y['stop_ord'][:,:,0]<y['hit_ord'][:,:,1])))
 early=np.stack([good&(hit<=h) for h in [1000,3000,5000]],axis=-1)
 adverse=np.stack([bad&(spread|(stop<=h)) for h in [1000,3000,5000]],axis=-1)
 return early,adverse,.5*(early.mean(-1)-adverse.mean(-1))
def main():
 pins={}
 for n in [40,41]:
  p=next((ROOT/f'LN{n}').glob('*.zip'))
  with zipfile.ZipFile(p) as z:
   mf=json.loads(z.read('MANIFEST.json'));assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in mf.items());pins[p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'members':len(mf)}
 (R/'source_pins.json').write_text(json.dumps(pins,indent=2));xs=[];ys=[];data=[];forensic=[]
 for m in range(1,10):
  a,x,y=load(m);valid,tr,ca,dg=blocks(a,y);q=np.memmap(f'/tmp/ln35/month{m:02}.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');fi=a[:,0]+1;e,b,tar=targets(y,x,q['a'][fi]-q['b'][fi]);n=int((a[:,5]==0).sum());ix=np.flatnonzero(tr&(a[:,5]==0));xs.append(np.array(x[ix]).reshape(-1,76));ys.append(tar[ix].ravel());
  for name,s in [('ledger',np.where(a[:,5]==1,a[:,3],0)),('LN40',np.where(a[:,5]==0,a[:,3],0)),('LN36',a[:,4])]:
   for block,mask in [('fit',tr),('cal',ca),('diag',dg)]:
    j=np.flatnonzero(mask&(s!=0));d=(s[j]<0).astype(int);v=x[j,d];ev=e[j,d];bv=b[j,d];row=dict(month=m,source=name,block=block,n=len(j),**{f'clean{h}':int(ev[:,k].sum()) for k,h in enumerate([1,3,5])},**{f'adverse{h}':int(bv[:,k].sum()) for k,h in enumerate([1,3,5])})
    for k,f in [('spread',70),('speed',12),('move3',28),('eff3',29),('position3',30),('recovery3',33),('sync1',23)]:
     row[k+'_clean']=float(v[ev[:,2],f].mean()) if ev[:,2].any() else 0;row[k+'_adverse']=float(v[bv[:,2],f].mean()) if bv[:,2].any() else 0
    forensic.append(row)
  data.append((m,a[:n],y[:n],e[:n],b[:n],ca[:n],dg[:n]))
 pd.DataFrame(forensic).to_csv(R/'entry_forensic.csv',index=False)
 X=np.concatenate(xs);Y=np.concatenate(ys);print('fit rows',len(X),flush=True);cfg=dict(objective='regression',learning_rate=.065,num_leaves=15,max_bin=63,min_data_in_leaf=350,lambda_l2=18,verbosity=-1,num_threads=4,seed=4201,force_col_wise=True);md=lgb.train(cfg,lgb.Dataset(X,label=Y),num_boost_round=48);md.save_model(str(R/'early.txt'));del X,Y,xs,ys
 ds=[];target=0;dis=[]
 for m,a,y,e,b,ca,dg in data:
  _,x,_=load(m);z=md.predict(np.array(x[:len(a)]).reshape(-1,76),num_threads=4).reshape(-1,2).astype('f4');old=np.load(f'/tmp/ln41/pred{m:02}.npy')[:,:,1];np.save(W/f'early{m:02}.npy',z);target+=int((ca&(a[:,3]!=0)).sum());ds.append((m,a,y,e,b,ca,dg,z,old))
  for bn,mask in [('cal',ca),('diag',dg)]:
   dis.append(dict(month=m,block=bn,n=int(mask.sum()),early_auc=roc_auc_score(e[mask,:,2].ravel(),z[mask].ravel()),old_auc=roc_auc_score(e[mask,:,2].ravel(),old[mask].ravel())))
 pd.DataFrame(dis).to_csv(R/'entry_discrimination.csv',index=False)
 rows=[];settings={}
 def select(name,w=None):
  def sc(z,o):return o+w*z
  if w is not None:
   lo,hi=-5.,5.
   # same proposal target on calibration incl invalid paths as LN41 original
   def cm(a):return (a[:,1]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)&(a[:,2]-a[:,1]<=2000)&(a[:,1]//DAY%5==0)
   cap=sum(int((cm(a)&(a[:,3]!=0)).sum()) for _,a,*_ in ds)
   for _ in range(24):
    th=(lo+hi)/2;n=sum(int(cm(a)[admit(a[:,1],sc(z,o).max(1),np.where(sc(z,o)[:,0]>=sc(z,o)[:,1],1,-1).astype('i4'),th)].sum()) for _,a,y,e,b,ca,dg,z,o in ds)
    if n>cap:lo=th
    else:hi=th
   settings[name]=dict(weight=w,threshold=hi,cal_target=cap)
  for m,a,y,e,b,ca,dg,z,o in ds:
   if name=='vote3':s=a[:,3];ix=np.flatnonzero(s)
   elif name=='clean':s=np.where(o[:,0]>=o[:,1],1,-1).astype('i4');ix=admit(a[:,1],o.max(1),s,-0.15966415405273438)
   else:
    u=sc(z,o);s=np.where(u[:,0]>=u[:,1],1,-1).astype('i4');ix=admit(a[:,1],u.max(1),s,hi)
   g=grade(a,y,ix,s)
   valid=(a[:,2]-a[:,1]<=2000)&(y['valid']==1).all(1)
   for row,mask in zip(g,[valid,ca,dg]):
    k=ix[mask[ix]];d=(s[k]<0).astype(int);row.update({f'early{h}':int(e[k,d,j].sum()) for j,h in enumerate([1,3,5])});row.update({f'bad{h}':int(b[k,d,j].sum()) for j,h in enumerate([1,3,5])});row.update(month=m,policy=name);rows.append(row)
   pd.DataFrame(dict(decision_time_msc=a[ix,1],fill_quote_ordinal=a[ix,0]+1,fill_time_msc=a[ix,2],side=s[ix])).to_csv(W/f'{name}_{m:02}.csv.gz',index=False)
 for name,w in [('vote3',None),('clean',None),('early25',.25),('early50',.5),('early100',1.)]:select(name,w)
 df=pd.DataFrame(rows);df.to_csv(R/'entry_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True);n=g.eligible
 for k in ['early1','early3','early5','bad1','bad3','bad5','first50','first100']:g[k+'_pct']=100*g[k]/n
 g['meanreward']=g.sumreward/n;g['mean30']=g.sum30/n/100;g.to_csv(R/'entry_summary.csv');(R/'entry_settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','early5_pct','bad5_pct','meanreward','mean30']].to_string(),flush=True)
if __name__=='__main__':main()
