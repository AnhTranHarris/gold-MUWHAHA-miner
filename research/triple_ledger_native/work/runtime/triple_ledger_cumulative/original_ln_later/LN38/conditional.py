import os,sys,json
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
P=Path(__file__).resolve().parent;R=P/'results';W=Path('/tmp/ln38');sys.path.insert(0,str(P.parent/'LN36'))
from research import read,blocks,admit,match,grade,DAY,U
import numpy as np,pandas as pd,numba as nb
# Calibration block split by 5-day cycle parity. Estimate from A, tune volume on B; diagnostic blocks separate.
@nb.njit(cache=True)
def context(t,d,c,fast,flow,p,base):
 n=len(t);cells=np.empty((n,3),np.int32);v=np.empty(n,np.float32);co=np.empty(n,np.float32);s=np.empty(n,np.int8);prev=0.;last=-10**18
 for j in range(n):
  dt=t[j]-last
  if dt>3000:prev=0.
  else:prev*=np.exp(-dt/1200.)
  f=.65*d[j]+.35*fast[j];sm=.75*f+.25*prev;ag=1. if f*prev>0 else .75;cf=1. if sm*flow[j]>0 else .85;dv=sm*ag*cf;side=1 if dv>=0 else -1
  conf=abs(dv);vol=p[j,34];sp=base[j,27];spread_bin=0 if sp<.16 else (1 if sp<.22 else (2 if sp<.32 else 3));vol_bin=0 if vol<.6 else (1 if vol<1.5 else 2);confidence_bin=0 if conf<.03 else (1 if conf<.08 else (2 if conf<.16 else 3));k=spread_bin*12+vol_bin*4+confidence_bin
  # short-term reclaim conditional on forecast direction, rather than automatic reversal
  trend=side*p[j,30]/(.05+vol);micro=side*p[j,0]/(.05+p[j,4]);tr=0 if trend<-.2 else (2 if trend>.2 else 1);mi=0 if micro<-.15 else (2 if micro>.15 else 1);k1=k*9+tr*3+mi
  # longer virtual state agrees or disagrees; coarse session; neither overrides direction
  virt=side*base[j,49];vb=0 if virt<-.2 else (2 if virt>.2 else 1);ss=int(t[j]%86400000//28800000);k2=k1*9+vb*3+ss
  cells[j,0]=k;cells[j,1]=k1;cells[j,2]=k2;v[j]=conf;co[j]=c[j];s[j]=side;prev=sm;last=t[j]
 return cells,v,co,s

def inputs(m):
 a,f=read(m);p=np.memmap(W/f'base{m:02}.bin','f4','r',shape=(len(a),60));z=np.load(f'/tmp/ln36/score{m:02}.npy',mmap_mode='r');t=np.ascontiguousarray(a['t']);_,ca,di=blocks(a);A=ca&(t//DAY//5%2==0);B=ca&~A;cell,v,co,s=context(t,z[:,2],z[:,3],z[:,4],f[:,59],p,a['x']);return a,t,A,B,di,cell,v,co,s

def run():
 sizes=[48,432,3888];sums=[np.zeros((k,3),'f8') for k in sizes];counts=[np.zeros(k,'f8') for k in sizes];data=[]
 for m in range(1,10):
  a,t,A,B,di,cell,v,co,s=inputs(m);eligible=A&np.isfinite(a['y'][:,0,3]);ix=np.flatnonzero(eligible);y=a['y'][ix]/100.;r=.6*y[:,:,3]+.4*y[:,:,5];d=.5*(r[:,0]-r[:,1])*s[ix];common=r.mean(1);# raw payoffs, robust truncation to avoid rare price spike domination
  for k in range(3):
   ids=cell[ix,k];counts[k]+=np.bincount(ids,minlength=sizes[k]);
   for j,val in enumerate([np.clip(d,-5,5),np.clip(common,-3,3),d>0]):sums[k][:,j]+=np.bincount(ids,weights=val,minlength=sizes[k])
  data.append((m,a,t,A,B,di,cell,v,co,s))
 prior=np.array([.02,-.20,.5]);tab=[]
 for k in range(3):
  shrink=[500.,300.,200.][k];p=np.broadcast_to(prior,(sizes[k],3)) if k==0 else np.repeat(tab[-1],9,axis=0);tab.append((sums[k]+shrink*p)/(counts[k][:,None]+shrink))
 out=[]
 for k in range(3):
  out.append(pd.DataFrame(dict(level=k,cell=np.arange(sizes[k]),n=counts[k],edge=tab[k][:,0],common=tab[k][:,1],win=tab[k][:,2])))
 pd.concat(out).to_csv(R/'conditional_table.csv',index=False);print('TRAIN',int(counts[0].sum()),flush=True)
 # 3 distinct conditional mechanisms: score shrinkage, empirical economic estimate, no reverse
 names=['ln36','conditional_blend25','conditional_blend50','conditional_full','conditional_no_flip'];A2=[];cap=0
 for m,a,t,A,B,di,cell,v,co,s in data:
  raw=[(co+v,s)];est=tab[2][cell[:,2]];ed=est[:,0];cm=est[:,1]
  for w,flip in [(.25,True),(.5,True),(1.,True),(1.,False)]:
   e=(1-w)*v+w*ed;c=(1-w)*co+w*cm;raw.append(((c+(np.abs(e) if flip else e)).astype('f4'),(s*np.where(e>=0,1,-1)).astype('i1') if flip else s))
  cap+=int(B[admit(t,raw[0][0],-0.15332501384136776,1500)].sum());r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');A2.append((m,a,t,A,B,di,raw,rt,rs,ids))
 print('CAP',cap,flush=True);rows=[];st={}
 for k,name in enumerate(names):
  lo=-3.;hi=3.
  for _ in range(20):
   th=(lo+hi)/2;n=sum(int(B[admit(t,raw[k][0],th,1500)].sum()) for m,a,t,A,B,di,raw,rt,rs,ids in A2);lo,hi=(th,hi) if n>cap else (lo,th)
  if k==0:hi=-0.15332501384136776
  st[name]=dict(threshold=hi,mode=k,calibration_B_target=cap)
  for m,a,t,A,B,di,raw,rt,rs,ids in A2:
   sc,side=raw[k];ix=admit(t,sc,hi,1500)
   for bn,mask in [('all',None),('fitA',A),('calB',B),('diag',di)]:
    j=ix if mask is None else ix[mask[ix]];rm=np.ones(len(rt),bool) if mask is None else (rt%DAY>=120000)&(rt%DAY<DAY-32000)&((rt//DAY%5==1) if bn=='diag' else ((rt//DAY%5==0)&(rt//DAY//5%2==(0 if bn=='fitA' else 1))));rows.append(dict(month=m,policy=name,block=bn,**grade(a,j,side[j],rt[rm],rs[rm],ids[rm])))
  print('EVAL',name,hi,flush=True)
 df=pd.DataFrame(rows);df.to_csv(R/'conditional_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g.to_csv(R/'conditional_summary.csv');print(g[['proposals','matches','mean30','meanbar','combined']].to_string(),flush=True);st['selected']=str(g.xs('calB',level='block').drop('ln36').combined.idxmax());(R/'conditional_settings.json').write_text(json.dumps(st,indent=2))
if __name__=='__main__':run()
