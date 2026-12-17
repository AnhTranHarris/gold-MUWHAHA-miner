from develop39 import *
@nb.njit(cache=True)
def norms(t,s,spread,vol):
 out=np.empty((len(s),6),np.float32);mean=np.zeros(2);var=np.full(2,.01);last=-10**18;start=0
 for j in range(len(s)):
  dt=t[j]-last
  if dt>14400000:
   mean[:]=s[j];var[:]=.01;start=t[j];dt=0
  warm=min(1.,(t[j]-start)/120000.);d0=s[j]-mean[0];d1=s[j]-mean[1];z0=d0/(.03+np.sqrt(max(0.,var[0])));z1=d1/(.03+np.sqrt(max(0.,var[1])));
  out[j,0]=s[j];out[j,1]=s[j]-.5*warm*mean[0];out[j,2]=s[j]-.8*warm*mean[1];out[j,3]=s[j]+.06*warm*max(-4.,min(4.,z0));out[j,4]=s[j]+.06*warm*max(-4.,min(4.,z1));out[j,5]=warm*z0+(1-warm)*s[j]/.1
  for k in range(2):
   a=1.-np.exp(-max(1.,float(dt))/(1800000. if k==0 else 7200000.));d=s[j]-mean[k];mean[k]+=a*d;var[k]=(1-a)*(var[k]+a*d*d)
  last=t[j]
 return out
names=['ln36','demean30','demean120','relative30','relative120','relative_only']
A=[];forensic=[]
for m in range(1,10):
 a,t,p,h,d,c,ca,aa,bb,di=inputs(m);sc=c+np.abs(d);side=np.where(d>=0,1,-1).astype('i1');raw=norms(t,sc,a['x'][:,27],h[:,20]);ix=admit(t,sc,TH,1500)
 for bn,b in [('all',np.ones(len(t),bool)),('cal',ca),('diag',di)]:
  z=sc[b];v=a['y'][ix[b[ix]],(side[ix[b[ix]]]<0).astype('i4')]/100;forensic.append(dict(month=m,block=bn,candidates=len(z),proposals=int(b[ix].sum()),score_median=np.median(z),score_p90=np.percentile(z,90),score_p99=np.percentile(z,99),mean_spread=a['x'][b,27].mean(),mean_quote_rms=h[b,20].mean(),mean_selected30=np.nanmean(v[:,3])))
 r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');A.append((m,a,t,ca,di,rt,rs,ids,np.ascontiguousarray(raw.T),side));print('norm',m,flush=True)
pd.DataFrame(forensic).to_csv(R/'score_regime_forensics.csv',index=False);cap=sum(int(ca[admit(t,z[0],TH,1500)].sum()) for m,a,t,ca,di,rt,rs,ids,z,side in A);rows=[];settings={}
for k,n in enumerate(names):
 lo=-10.;hi=10.
 for _ in range(22):
  th=(lo+hi)/2;ct=sum(int(ca[admit(t,z[k],th,1500)].sum()) for m,a,t,ca,di,rt,rs,ids,z,side in A);lo,hi=(th,hi) if ct>cap else (lo,th)
 if k==0:hi=TH
 settings[n]=dict(threshold=hi,mode=k,volume_target=cap)
 for m,a,t,ca,di,rt,rs,ids,z,side in A:
  ix=admit(t,z[k],hi,1500)
  for bn,b,br in [('all',None,-1),('cal',ca,0),('diag',di,1)]:
   j=ix if b is None else ix[b[ix]];rm=np.ones(len(rt),bool) if b is None else ((rt//DAY%5==br)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));rows.append(dict(month=m,policy=n,block=bn,**grade(a,j,side[j],rt[rm],rs[rm],ids[rm])))
 print('eval',n,hi,flush=True)
df=pd.DataFrame(rows);df.to_csv(R/'norm_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g.to_csv(R/'norm_summary.csv');sel=g.xs('cal',level='block').drop('ln36').combined.idxmax();settings['selected']=str(sel);(R/'norm_settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','matches','mean30','meanbar','combined']].to_string(),flush=True)
