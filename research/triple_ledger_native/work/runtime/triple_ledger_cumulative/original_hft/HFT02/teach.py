import os,sys,pathlib,ctypes as C,numpy as np,pandas as pd
os.environ['DDEI_RAW']='/tmp/ddei07raw';os.environ['OPENBLAS_NUM_THREADS']='1'
D=pathlib.Path(__file__).parent;sys.path.insert(0,str(D.parent/'DDEI06'));import research as R
L=C.CDLL(str(D/'teacher.so'));L.teacher.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p]
m=int(sys.argv[1]);q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');f,s,r,n=R.source(m,q,gap);out=np.zeros((len(f),6,15),'f4');L.teacher(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,r.ctypes.data,len(f),out.ctypes.data);rows=[]
for k in range(6):
 x=out[:,k];valid=x[:,0]>0
 for cohort,mask in [('large',x[:,1]>=200),('medium',(x[:,1]>=50)&(x[:,1]<200)),('smallwin',(x[:,1]>0)&(x[:,1]<50)),('smallloss',(x[:,1]<=0)&(x[:,1]>=-50)),('largeloss',x[:,1]<-50)]:
  for side in [0,1]:
   a=x[valid&mask&(s==side)];
   if not len(a):continue
   rows.append(dict(month=m,landmark=[250,500,1000,2000,5000,-1][k],cohort=cohort,side=side,n=len(a),final=a[:,1].sum(),mark=a[:,2].sum(),negative=(a[:,2]<=0).sum(),peak=a[:,3].sum(),mae=a[:,4].sum(),giveback=a[:,7].sum(),repair=a[:,8].sum(),fast_aligned=(a[:,9]>0).sum(),slow_aligned=(a[:,11]>0).sum(),fast_reversal=((a[:,9]<0)&(a[:,11]>0)).sum(),fast_eff=a[:,10].sum(),slow_eff=a[:,12].sum(),remaining_ms=a[:,6].sum(),next250known=np.isfinite(a[:,13]).sum(),next250cash=np.nansum(a[:,13]),spread=a[:,14].sum()))
pd.DataFrame(rows).to_csv(D/f'teacher_{m}.csv',index=False);print(m,n,len(f),int((out[:,:,0]>0).sum()),flush=True)
