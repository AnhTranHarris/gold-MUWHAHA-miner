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
