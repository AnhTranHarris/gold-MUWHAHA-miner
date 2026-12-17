import sys,zipfile,hashlib
import numpy as np,pandas as pd
from formula import P,O,W,get,basis
z=zipfile.ZipFile(P.parent/'AOVL30_v2_full_corpus_research.zip');assert z.testzip() is None;manifest=z.read('SHA256SUMS').decode().splitlines();assert all(hashlib.sha256(z.read(line.split(maxsplit=1)[1].lstrip('*').removeprefix('./'))).hexdigest()==line.split()[0] for line in manifest);print('parent verified',len(manifest));rng=np.random.default_rng(30017);rows=[]
for m in range(1,10):
 r,q=get(m);ix=np.sort(rng.choice(len(r),50,replace=False));a=r[ix];count=0
 for s in range(2):
  f,n=basis(a,q,s,True)
  for j in range(len(a)):
   b,_=basis(a[j:j+1],q[:int(a['f'][j])],s,True);assert np.array_equal(f[j],b[0]),(m,s,j);count+=len(n)
 rows.append((m,len(ix),count));print('prefix',m,count)
pd.DataFrame(rows,columns=['month','rows','feature_comparisons']).to_csv(O/'new_feature_prefix_qa.csv',index=False)
