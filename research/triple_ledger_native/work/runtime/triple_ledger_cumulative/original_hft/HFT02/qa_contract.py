"""Independent scalar check of every long-contract label on selected prefix events."""
import sys, pathlib, numpy as np, pandas as pd
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import develop as V
rows=[]
for m in range(2,10):
 q=V.R.raw(m); g=V.gap(q); f,s,r=V.read(m,V.R.CF[0],q,g)
 ix=V.sample(m,0,len(f))[2][:10]; z=V.make(q,f,s,r,ix,True); count=0
 for i in range(len(ix)):
  a=int(z['f'][i]); e=a
  while e+1<len(q) and int(q['t'][e+1])-int(q['t'][a])<=30000 and int(q['t'][e+1])-int(q['t'][e])<=2000:e+=1
  def cash(j):return int(q['b'][a])-int(q['a'][j])-2 if z['s'][i] else int(q['b'][j])-int(q['a'][a])-2
  lo,hi=map(int,z['off'][i:i+2]);
  if hi<=lo:continue
  for row in np.unique(np.linspace(lo,hi-1,3,dtype=int)):
   j=a+int(z['o'][row]); v=cash(j)
   for h in range(11):
    if h==0:req=j
    else:
     due=min(int(q['t'][a])+28000,int(q['t'][j])+(2000 if h==9 else 28000));target={2:0,3:50,4:100,5:200,6:300,7:v+50,8:v+100,9:max(0,v+25)}.get(h); peak=v; req=-1
     for u in range(j,e+1):
      w=cash(u);peak=max(peak,w)
      if int(q['t'][u])>=due or (target is not None and w>=target) or (u>j and h==9 and w<=v-50) or (u>j and h==10 and peak>=max(50,v+25) and w<=peak-30):req=u;break
    for l,lat in enumerate(V.LAT):
     p=req+1
     if req<0:p=e+1
     else:
      while p<=e and int(q['t'][p])<int(q['t'][req])+lat:p+=1
     ok=p<=e;assert ok==bool(z['k'][row,h,l]),(m,i,row,h,l,'known')
     if ok:assert int(z['y'][row,h,l])==max(-30000,min(30000,cash(p))),(m,i,row,h,l,'cash')
     count+=1
 rows.append({'month':m,'paths':len(ix),'checks':count});print(m,count,flush=True)
pd.DataFrame(rows).to_csv(pathlib.Path(__file__).parent/'contract_qa.csv',index=False)
