import hashlib,zipfile,io
import numpy as np,pandas as pd
from pathlib import Path
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl10');P=Path('/tmp/aovl7');raw=Path('/tmp/aovl2/raw');Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
with zipfile.ZipFile(O.parent/'AOVL30_v9_economic_resilience_research.zip') as z:pins=pd.read_csv(io.BytesIO(z.read('AOVL30_v9/source_receipt.csv')))
rng=np.random.default_rng(1006);receipts=[];qa=[];cont=[]
for m in range(1,10):
 f=raw/f'month{m:02}.bin';h=hashlib.file_digest(f.open('rb'),'sha256').hexdigest();assert h==pins[pins.month==m].sha256.iloc[0];a=np.fromfile(P/f'input{m}.bin',R);q=np.memmap(f,Q,'r');t=np.array(q['t']);g=a['valid']>0;lab=np.memmap(T/f'm{m}.label','i4','r').reshape(-1,2,6);c=np.memmap(T/f'm{m}.cont','f4','r').reshape(-1,34);assert np.array_equal(lab[g,:,0],a['y'][g]);receipts.append(dict(month=m,quotes=len(q),candidates=len(a),strict=int(g.sum()),sha256=h));last=np.flatnonzero(np.diff(t)>2000)+1
 for i in rng.choice(np.flatnonzero(g),100,replace=False):
  f0=int(a['f'][i]);horizon=t[f0]+30000;end=np.searchsorted(t,horizon,side='right');ix=np.arange(f0+1,end);dur=np.minimum(horizon,t[ix+1])-t[ix];ys=np.stack([q['b'][ix]-q['a'][f0]-2,q['b'][f0]-q['a'][ix]-2],axis=1)
  for s in (0,1):
   y=ys[:,s];peak=y.argmax();run=long=0
   for v,d in zip(y,dur):run=run+int(d) if v>0 else 0;long=max(long,run)
   ans=[int(y[peak]),min(0,int(y[:peak+1].min())),long,int(np.floor((np.maximum(y,0)*dur).sum()/30000+.5)),int(np.floor((np.maximum(y-20,0)*dur).sum()/30000+.5)),int(t[ix[peak]]-t[f0])];assert np.array_equal(ans,lab[i,s]),(m,i,s,ans,lab[i,s]);qa.append(dict(month=m,row=i,side=s,metrics=6))
 for i in rng.choice(len(a),100,replace=False):
  d=int(a['f'][i])-1;z=t[d];v=[]
  for w in (1000,5000,30000,120000,300000):
   l=np.searchsorted(t[:d+1],z-w);gap=np.diff(t[l:d+1]);n=max(1,d-l);v.extend([np.log1p(d-l)/10,(gap>250).sum()/n,(gap>1000).sum()/n,(gap>2000).sum()/n,np.log1p(np.maximum(gap-250,0).sum()/w),np.log1p((q['a'][l:d+1]-q['b'][l:d+1]).mean())/5])
  k=np.searchsorted(last,d,side='right');v.extend([min(1.,np.log1p(z-t[last[k-1]])/16) if k else 1.,np.log1p(t[d]-t[d-1] if d else 0)/12,np.sin(2*np.pi*(z%86400000)/86400000),np.cos(2*np.pi*(z%86400000)/86400000)]);assert np.allclose(v,c[i],rtol=1e-6,atol=1e-6),(m,i);cont.append(dict(month=m,row=i,metrics=34))
 print('source and scalar checks',m,flush=True)
pd.DataFrame(receipts).to_csv(O/'source_receipt.csv',index=False);pd.DataFrame(qa).to_csv(O/'scalar_qa.csv',index=False);pd.DataFrame(cont).to_csv(O/'continuity_qa.csv',index=False)
