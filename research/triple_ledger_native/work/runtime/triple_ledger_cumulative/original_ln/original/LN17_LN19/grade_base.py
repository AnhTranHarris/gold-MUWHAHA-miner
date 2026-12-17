import numpy as np,pandas as pd,numba as nb,pathlib,sys,json
P=pathlib.Path(__file__).parent
D=np.dtype([('t','<i8'),('p','<f4',(6,))]);
@nb.njit
def emit(t,p,h,l,mode):
 out=np.empty(len(t),np.int32);n=0;ready=np.ones(2,np.bool_)
 for i in range(len(t)):
  d=0 if p[i,0]>=p[i,1] else 1
  if mode==0:
   if p[i,d]>=h:out[n]=i;n+=1
  elif mode==1:
   for j in range(2):
    if p[i,j]<l:ready[j]=True
   if ready[d] and p[i,d]>=h:out[n]=i;n+=1;ready[d]=False
  else:
   if max(p[i,0],p[i,1])<l:ready[0]=True
   if ready[0] and p[i,d]>=h:out[n]=i;n+=1;ready[0]=False
 return out[:n]
@nb.njit
def match(a,b):
 i=j=n=0
 while i<len(a) and j<len(b):
  if a[i]<b[j]-1000:i+=1
  elif a[i]>b[j]+1000:j+=1
  else:n+=1;i+=1;j+=1
 return n

def evalp(t,p,target,h,l,mode):
 ix=emit(t,p,h,l,mode); tt=t[ix]; d=p[ix,0]>=p[ix,1]; n=match(tt[d],target[target[:,4]>0,2])+match(tt[~d],target[target[:,4]<0,2]);return dict(proposals=len(ix),timing=match(tt,target[:,2]),joint=n,unmatched=len(ix)-n)
def scores(a,k):
 p=a['p'];return np.ascontiguousarray(p[:,k*2:k*2+2] if k<3 else .5*p[:,:2]+.5*p[:,2:4])
if __name__=='__main__':
 m=int(sys.argv[1]);a=np.fromfile(P/sys.argv[2],D);t=a['t'].copy();target=np.loadtxt(P/f'target_{m:02}.txt',dtype='i8');rows=[]
 if m==5:
  for k in range(4):
   p=scores(a,k);hgrid=np.unique(np.quantile(p.max(1),[.94,.96,.97,.98,.985,.99,.992,.994,.995,.996,.997,.998]))
   for h in hgrid:
    for mode,ratio in [(0,1),(1,1),(1,.9),(1,.7),(2,.9)]:
     r=evalp(t,p,target,float(h),float(h*ratio),mode);rows.append(dict(k=k,hi=h,lo=h*ratio,mode=mode,month=m,ledger=len(target),**r))
  d=pd.DataFrame(rows);d.to_csv(P/'calibration.csv',index=False);g=d[(d.proposals>=.85*len(target))&(d.proposals<=1.15*len(target))];best=g.sort_values('joint',ascending=False).groupby('k').head(1);best.to_json(P/'selected.json',orient='records');print(best.to_string(index=False))
 else:
  for r in json.loads((P/'selected.json').read_text()):
   p=scores(a,r['k']);rows.append(dict(k=r['k'],hi=r['hi'],lo=r['lo'],mode=r['mode'],month=m,ledger=len(target),**evalp(t,p,target,r['hi'],r['lo'],r['mode'])))
  d=pd.DataFrame(rows);d.to_csv(P/f'results_{m:02}.csv',index=False);print(d.to_string(index=False))
