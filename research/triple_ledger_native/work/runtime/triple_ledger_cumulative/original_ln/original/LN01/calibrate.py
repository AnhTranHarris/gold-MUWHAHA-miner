import numpy as np, numba as nb, json, pathlib
P=pathlib.Path(__file__).parent
D=np.dtype([('stamp','<i8'),('fill','<i8'),('bid','<i4'),('ask','<i4'),('p','<f4',(3,)),('hb','<f4'),('hs','<f4')]);a=np.memmap(P/'score_05.bin',D,mode='r'); p=np.ascontiguousarray(a['p'][:,1:]);t=np.ascontiguousarray(a['fill']);target=np.loadtxt(P/'target_05.txt',dtype='i8');
@nb.njit
def select(p,hi,lo):
 out=np.empty(len(p),np.int32);n=0;armed=np.ones(2,np.bool_)
 for j in range(len(p)):
  for d in range(2):
   if p[j,d]<lo:armed[d]=True
  d=0 if p[j,0]>=p[j,1] else 1
  if p[j,d]>=hi and armed[d]:out[n]=j;n+=1;armed[d]=False
 return out[:n]
@nb.njit
def match(t,s,u,v):
 i=j=n=0
 while i<len(t) and j<len(u):
  if s[i]!=v[j]: # caller passes same-side arrays only
   return -1
  if t[i]<u[j]-1000:i+=1
  elif t[i]>u[j]+1000:j+=1
  else:n+=1;i+=1;j+=1
 return n
rows=[]
for hi in np.linspace(.035,.17,28):
 for frac in [.45,.65,.85,1.0]:
  lo=hi*frac;idx=select(p,hi,lo);d=np.where(p[idx,0]>=p[idx,1],1,-1);n=0
  for sd in [1,-1]:
   tt=t[idx[d==sd]];u=target[target[:,4]==sd,2];n+=match(tt,np.full(len(tt),sd),u,np.full(len(u),sd))
  rows.append(dict(hi=float(hi),lo=float(lo),proposals=len(idx),matched=int(n),coverage=float(n/len(target)),precision=float(n/max(1,len(idx)))))
# Constrain proposal count near the reference count, then maximize joint matching. Not a live trade-count cap.
valid=[r for r in rows if .85*len(target)<=r['proposals']<=1.15*len(target)];best=max(valid,key=lambda r:r['matched']) if valid else min(rows,key=lambda r:abs(r['proposals']-len(target)));print(best);(P/'calibration.json').write_text(json.dumps({'selected':best,'all':rows},indent=2))
