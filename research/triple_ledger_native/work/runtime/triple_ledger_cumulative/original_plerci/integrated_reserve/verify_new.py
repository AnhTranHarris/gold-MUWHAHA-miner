from policy_model import *
from pathlib import Path
import hashlib,zipfile
D=Path(__file__).resolve().parent; P=D.parent; rows=[]
def check(name,n,err=0):rows.append(dict(check=name,count=n,max_error=err,status='PASS'))
for m in (3,4):
 c=Conditional(m);a=pd.read_csv(ROOT/f'enriched_{m:02}.csv');a=a.sample(128,random_state=m);err=0;n=0
 for _,r in a.iterrows():
  x=np.array([r.get(f'x{i}',0) for i in range(60)]);act=int(r.act);p=c.predict(x,act)
  if p is None:continue
  ct,sc,tree,g,day,Y=c.models[act,int(x[0])];ds,ix=tree.query((x[COLS]-ct)/sc,k=min(256,len(Y)));dist=np.sqrt(ds**2/len(COLS)+((Y[ix,8]-x[7])/(1+abs(x[7])))**2);order=np.argsort(dist,kind='stable');sel=[];seen=set()
  for i in order:
   if g[ix[i]] in seen:continue
   seen.add(g[ix[i]]);sel.append(i)
   if len(sel)==32:break
  j=ix[sel];d=dist[sel];v=Y[j];w=1/(1+d*d);days=np.unique(day[j]);
  for dayi in days:
   mask=day[j]==dayi;w[mask]/=w[mask].sum()*len(days)
  h=x[7]+v[:,0];e=x[7]+v[:,1];res=(h<0)&(e>=0);harm=(h>=0)&(e<0)
  Z=np.column_stack([res,harm,v[:,2],e-h,v[:,3],v[:,4],v[:,5],v[:,6],v[:,7],res.astype(int)-harm.astype(int),(v[:,4]>0)|(v[:,16]>v[:,15]),v[:,10]>v[:,9],v[:,10]<v[:,9],(v[:,12]<3).astype(int)-(v[:,11]<3).astype(int),v[:,14]-v[:,13],v[:,2]>0,v[:,2]<0]);
  def tail(z):
   ids=np.argsort(-z);ws=w[ids];take=np.clip(.05-np.r_[0,np.cumsum(ws)[:-1]],0,ws);return np.dot(take,z[ids])/.05
  ref=np.r_[w@Z,tail(v[:,9]),tail(v[:,10]),len(sel),len(days),d[-1]];delta=np.max(abs(ref-p));assert delta<1e-9,(m,delta);err=max(err,delta);n+=len(p)
 check(f'month {m} independent native prediction values',n,err)
 # Independently reconstruct original regime snapshots directly from verified raw quotes.
 q=np.memmap(f'/tmp/whatif_raw/month{m:02}.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');err=0
 for _,r in a.iterrows():
  j=int(r.ord);ref=[]
  for W in (7000,30000,120000):
   l=np.searchsorted(q['t'],q['t'][j]-W,'left');s=q[l:j+1];mid=(s['a'].astype('f8')+s['b'])*.005;dd=(mid[-1]-mid[0])*(1-2*r.x0);move=np.abs(np.diff(mid)).sum();gap=np.diff(s['t']).max(initial=0)*.001;ref.extend([dd,dd/move if move else 0,gap,(j-l)*1000/max(1,s['t'][-1]-s['t'][0]),np.mean(s['a']-s['b'])/100])
  delta=np.max(abs(np.array(ref)-r[[f'x{i}' for i in range(45,60)]].to_numpy('f8')));assert delta<1e-8,(m,delta);err=max(err,delta)
 check(f'month {m} independent causal regime values',len(a)*15,err)
for f in ['enriched_02','enriched_03','stress_enriched']:
 if f=='enriched_03':z=P/'HybridGate_PLERCI_24_27_COOPERATIVE_PROTECTIVE_RELEASE_20261130.zip';n='wide_branches_03.csv'
 else:z=P/'HybridGate_PLERCI_28_31_COLD_START_RESERVE_STRESS_20261130.zip';n='branches_02.csv' if f=='enriched_02' else 'stress_branches.csv'
 a=pd.read_csv(ROOT/(f+'.csv'));b=pd.read_csv(zipfile.ZipFile(z).open(n));assert np.allclose(a[b.columns].to_numpy(),b.to_numpy(),rtol=0,atol=1e-9,equal_nan=True);check(f'{f} archived training rows',len(a))
for p in [D/'whatif_build/ARCHIVE_DEPENDENCIES.sha256',D/'whatif_build/RAW_QUOTES.sha256',D/'whatif_build/ORIGINAL_LOGGER_FILES.sha256',D/'plerci_cold/DERIVED_INPUTS.sha256']:
 n=0
 for line in p.read_text().splitlines():
  h,s=line.split();name=Path(s).name
  if p.name=='DERIVED_INPUTS.sha256':
   if '03' not in name and '04' not in name:continue
   t=Path(s)
  elif p.name=='RAW_QUOTES.sha256':t=Path('/tmp/whatif_raw')/name
  else:t=P/name
  assert hashlib.file_digest(t.open('rb'),'sha256').hexdigest()==h,t;n+=1
 check(p.name,n)
pd.DataFrame(rows).to_csv(D/'verification.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
