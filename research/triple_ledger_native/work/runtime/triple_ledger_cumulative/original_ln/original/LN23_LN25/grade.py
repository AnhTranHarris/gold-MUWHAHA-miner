import numpy as np,pandas as pd,numba as nb,pathlib,json,sys
P=pathlib.Path(__file__).parent
@nb.njit
def emit(p,h,l,mode):
 a=np.empty(len(p),np.int32);n=0;ready=np.ones(2,np.bool_)
 for i in range(len(p)):
  d=0 if p[i,0]>=p[i,1] else 1
  for j in range(2):
   if p[i,j]<l:ready[j]=True
  if p[i,d]>=h and (mode==0 or ready[d]):a[n]=i;n+=1;ready[d]=False
 return a[:n]
@nb.njit
def pairs(a,b):
 i=j=n=0;aa=np.empty(min(len(a),len(b)),np.int32);bb=aa.copy()
 while i<len(a) and j<len(b):
  if a[i]<b[j]-1000:i+=1
  elif a[i]>b[j]+1000:j+=1
  else:aa[n]=i;bb[n]=j;n+=1;i+=1;j+=1
 return aa[:n],bb[:n]
@nb.njit
def maxima(t,p,ref):
 out=np.full((len(ref),2),-1.,np.float32);i=0
 for j in range(len(ref)):
  while i<len(t) and t[i]<ref[j]-1000:i+=1
  k=i
  while k<len(t) and t[k]<=ref[j]+1000:
   for d in range(2):out[j,d]=max(out[j,d],p[k,d])
   k+=1
 return out

def calc(t,p,target,h,l,mode,detail=False):
 ix=emit(p,h,l,mode);tt=t[ix];d=np.where(p[ix,0]>=p[ix,1],1,-1);match_p=np.zeros(len(ix),bool);match_t=np.zeros(len(target),bool)
 for side in [1,-1]:
  a=np.flatnonzero(d==side);b=np.flatnonzero(target[:,4]==side);i,j=pairs(tt[a],target[b,2]);match_p[a[i]]=True;match_t[b[j]]=True
 n=int(match_t.sum());r=dict(proposals=len(ix),timing=len(pairs(tt,target[:,2])[0]),joint=n,unmatched=len(ix)-n,recall=n/len(target),precision=n/max(1,len(ix)))
 return (r,ix,d,match_p,match_t) if detail else r

def main(m,names,calibrate=False,tag=''):
 a=np.fromfile(P/f'score{m:02}{tag}.bin',np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(len(names)*2,))]));t=a['fill'].copy();assert np.all(np.diff(t)>=0) and np.all(a['t']<t);target=np.loadtxt(P/f'prior/target_{m:02}.txt',dtype='i8');rows=[];selected={};coh=[];phase=[]
 if not calibrate:selected=json.loads((P/f'selected{tag}.json').read_text())
 for k,name in enumerate(names):
  p=a['p'][:,k*2:k*2+2].copy()
  if calibrate:
   cand=[]
   for h in np.unique(np.quantile(p.max(1),[.95,.96,.97,.98,.985,.99,.991,.992,.993,.994,.995,.996,.997,.998,.999])):
    for mode,ratio in [(0,1),(1,1),(1,.9),(1,.7)]:
     r=calc(t,p,target,float(h),float(h*ratio),mode);cand.append(dict(name=name,h=float(h),l=float(h*ratio),mode=mode,month=m,ledger=len(target),**r))
   rows+=cand;elig=[r for r in cand if .95*len(target)<=r['proposals']<=1.15*len(target)];best=max(elig,key=lambda r:(r['joint'],r['precision'])) if elig else min(cand,key=lambda r:abs(r['proposals']-len(target)));selected[name]=best
  s=selected[name];r,ix,d,mp,mt=calc(t,p,target,s['h'],s['l'],s['mode'],True);print(name,m,r,flush=True);coh.append(dict(name=name,month=m,ledger=len(target),**r));mx=maxima(t,p,target[:,2]);miss=~mt;side=np.where(target[:,4]>0,0,1);correct=mx[np.arange(len(mx)),side]>=s['h'];opp=mx[np.arange(len(mx)),1-side]>=s['h'];off=np.searchsorted(target[:,2],t[ix]-1000);near=(off<len(target))&(target[np.minimum(off,len(target)-1),2]<=t[ix]+1000);coh[-1].update(no_candidate=int(np.sum(miss&(mx[:,0]<0))),neither=int(np.sum(miss&(mx[:,0]>=0)&~correct&~opp)),opposite=int(np.sum(miss&~correct&opp)),same=int(np.sum(miss&correct)),off_ledger=int(np.sum(~mp&~near)))
  for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
   z=(target[:,2]//1000)%60;w=(t[ix]//1000)%60;phase.append(dict(name=name,month=m,lo=lo,hi=hi,ledger=int(((z>=lo)&(z<hi)).sum()),joint=int((mt&(z>=lo)&(z<hi)).sum()),proposals=int(((w>=lo)&(w<hi)).sum())))
 if calibrate:pd.DataFrame(rows).to_csv(P/f'calibration{tag}.csv',index=False);(P/f'selected{tag}.json').write_text(json.dumps(selected,indent=2))
 pd.DataFrame(coh).to_csv(P/f'result{m:02}{tag}.csv',index=False);pd.DataFrame(phase).to_csv(P/f'phase{m:02}{tag}.csv',index=False)
if __name__=='__main__':main(int(sys.argv[1]),sys.argv[2].split(','),int(sys.argv[1])==5,sys.argv[3] if len(sys.argv)>3 else '')
