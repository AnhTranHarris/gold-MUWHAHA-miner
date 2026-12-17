from develop import *
from broad_eval import B

def gather():
 data=[];rr=[]
 for m in range(1,10):
  a,x,y=load(m);p=np.load(W/f'pred{m:02}.npy');a=a[:len(p)];y=y[:len(p)];b=np.memmap(W/f'broad_score{m:02}.bin',B,'r');j=np.searchsorted(b['ord'],a[:,0]);assert np.array_equal(b['ord'][j],a[:,0]);v=b[j];u=np.c_[v['c']+v['d'],v['c']-v['d']];p=p[:,:,1];good,tr,cal,diag=blocks(a,y);s=np.argmax(p,axis=1);t=np.argmax(u,axis=1);r=reward(y)
  for bn,mask in [('fit',tr),('cal',cal),('diag',diag)]:
   for name,h in [('agree',s==t),('disagree',s!=t)]:
    k=np.flatnonzero(mask&h);rr.append(dict(month=m,block=bn,group=name,n=len(k),sum_clean=float(r[k,s[k]].sum()),sum_broad=float(r[k,t[k]].sum())))
  data.append((m,a,y,p,u))
 df=pd.DataFrame(rr);df.to_csv(R/'cooperation_forensic.csv',index=False);g=df.groupby(['block','group']).sum(numeric_only=True);g['clean']=g.sum_clean/g.n;g['broad']=g.sum_broad/g.n;print(g[['n','clean','broad']].to_string(),flush=True);return data

def main():
 data=gather();target=json.loads((R/'settings.json').read_text())['clean_1.0']['target'];rows=[];settings={}
 for w in [.25,.5]:
  cache=[]
  for m,a,y,p,u in data:
   z=(1-w)*p+w*u;side=np.where(z[:,0]>=z[:,1],1,-1).astype('i4');t=a[:,1];f=a[:,2];cal=(t%DAY>=120000)&(f%DAY<DAY-32000)&(f-t<=2000)&(t//DAY%5==0);cache.append((m,a,y,z.max(1),side,cal))
  for ratio in [1.,.5]:
   cap=round(target*ratio);lo=-10.;hi=10.
   for _ in range(22):
    th=(lo+hi)/2;n=sum(int(cal[admit(a[:,1],z,s,th)].sum()) for m,a,y,z,s,cal in cache)
    if n>cap:lo=th
    else:hi=th
   name=f'coop{w}_{ratio}';settings[name]={'threshold':hi,'target':cap,'broad_weight':w}
   for m,a,y,z,s,cal in cache:
    ix=admit(a[:,1],z,s,hi);rows.extend(dict(month=m,policy=name,**r) for r in grade(a,y,ix,s))
    if ratio==1:pd.DataFrame(dict(decision_time_msc=a[ix,1],fill_quote_ordinal=a[ix,0]+1,fill_time_msc=a[ix,2],side=s[ix])).to_csv(R/f'{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
 df=pd.DataFrame(rows);df.to_csv(R/'coop_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');n=g.eligible
 for k in ['first50','first100','fast50','adverse50','positive','better']:g[k+'_pct']=100*g[k]/n
 for k in ['30','mae','mfe']:g['mean'+k]=g['sum'+k]/n/100
 for k in ['50','100','reward']:g['mean'+k]=g['sum'+k]/n
 g.to_csv(R/'coop_summary.csv');(R/'coop_settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','first50_pct','first100_pct','fast50_pct','meanreward','mean30']].to_string(),flush=True)
if __name__=='__main__':main()
