
from pathlib import Path
import numpy as np,pandas as pd,hashlib
P=Path(__file__).resolve().parent;R=P.parent;old=R/'hg_loss_focus46';W=Path('/tmp/hg49')
q=np.memmap('/tmp/hg_entryfix/raw/month04.bin',dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r');t=np.ascontiguousarray(q['t'])
assert hashlib.file_digest(open('/tmp/hg_entryfix/raw/month04.bin','rb'),'sha256').hexdigest()=='ab76bec19e51fd8fefbaec4487cc43c84068738e56a5de1e6b4c0531d3ea77fe'
rng=np.random.default_rng(4901)
def scalar(f,end,sd):
 j=np.arange(f+2,end+1);v=(q['b'][j]-q['a'][f]-2 if sd==0 else q['b'][f]-q['a'][j]-2);age=t[j]-t[f];pos=v>0
 cuts=np.flatnonzero(np.diff(np.r_[False,pos,False]));runs=list(zip(cuts[::2],cuts[1::2]));first=[-1]*3;floor=[0]*3;req=[-1]*3;longest=0
 for l,r in runs:
  longest=max(longest,int(age[r-1]-age[l]))
  for h,ms in enumerate([250,500,1000]):
   k=l+int(np.searchsorted(age[l:r],age[l]+ms))
   if k<r:
    if first[h]<0:first[h]=int(age[k]);req[h]=int(j[k])
    floor[h]=max(floor[h],int(v[l:k+1].min()))
 return np.array([longest,len(runs),*first,*floor],'i4'),req
def mark(f,j,sd):return int(q['b'][j])-int(q['a'][f])-2 if sd==0 else int(q['b'][f])-int(q['a'][j])-2
def execute(f,end,sd,req):
 out=np.array([req,int(t[req]) if req>=0 else -1,*([-1]*4),*([0]*4)],'i8')
 if req>=0:
  for k,lat in enumerate([0,250,1000,2000]):
   j=max(req+1,int(np.searchsorted(t,t[req]+lat,'left')))
   if j<=end:out[k+2]=j;out[k+6]=mark(f,j,sd)
 return out
# independent April original lifetime, 15s and 30s witness comparisons; all selected sample paths covered.
T=np.fromfile(W/'in04.bin','i8').reshape(-1,8);z=np.load(old/'derived_paths/m04.npz')['paths'];A=np.load(P/'derived_persistence/m04.npz')['persistence'];L=np.load(P/'april_latency_witness.npz')['out']
n=0;lc=0
for i in rng.choice(len(T),1024,False):
 f,e,s,_,u,net,_,_=map(int,T[i]);assert mark(f,e,s)*u==net
 for h,end in enumerate([int(np.searchsorted(t,t[f]+15000,'right')-1),int(np.searchsorted(t,t[f]+30000,'right')-1),e]):
  if z[i,h,0]<=0:continue
  for sd in [0,1]:
   y,req=scalar(f,end,sd);np.testing.assert_array_equal(y,A[i,h,sd]);n+=len(y)
   if h!=2:continue
   end=min(e,int(np.searchsorted(t,t[f]+30000,'right')-1))
   y,req=scalar(f,end,sd)
   j=np.arange(f+2,end,dtype='i8')
   for k,lat in enumerate([0,250,1000,2000]):
    dest=np.maximum(j+1,np.searchsorted(t,t[j]+lat));valid=dest<=end;jj=j[valid];dest=dest[valid]
    if len(dest):
     val=q['b'][dest]-q['a'][f]-2 if sd==0 else q['b'][f]-q['a'][dest]-2;ix=val.argmax()
     np.testing.assert_array_equal(L[i,sd,k,:3],[val[ix],jj[ix],dest[ix]])
    else:np.testing.assert_array_equal(L[i,sd,k,:3],[-1000000000,-1,-1])
    assert L[i,sd,k,12]==len(dest);lc+=4
    for h2,req0 in enumerate(req):
     k2=max(req0+1,int(np.searchsorted(t,t[req0]+lat))) if req0>=0 else -1
     ex=[mark(f,k2,sd),req0,k2] if 0<=k2<=end else [-1000000000,-1,-1]
     np.testing.assert_array_equal(L[i,sd,k,3+3*h2:6+3*h2],ex);lc+=3
pd.DataFrame([dict(persistence_scalar_values=n,latency_scalar_values=lc,source_trades_sampled=1024)]).to_csv(P/'scalar_qa.csv',index=False)
# Native lane: independent checks on 64 sampled trades per lane, both sides and horizons, plus all cash and maturity counts in qa_native.py
rows=[]
for path in sorted(P.glob('native_v12/**/*.npz')):
 a=np.load(path);v=a['ledger'];e=a['early'];p=a['persist'];ex=a['executable'] if 'executable' in a else None
 sampled=rng.choice(len(v),min(64,len(v)),False)
 n=0;ne=0
 for i in sampled:
  f=int(v[i,0]);mats=[int(e[i,0]),int(v[i,10])];covered=[bool(e[i,1]),bool(v[i,22])]
  for h in range(2):
   if not covered[h]:continue
   end=mats[h]-1
   for sd in [0,1]:
    y,req=scalar(f,end,sd);np.testing.assert_array_equal(y,p[i,h,sd]);n+=len(y)
    if ex is not None:
     np.testing.assert_array_equal(execute(f,end,sd,req[1]),ex[i,h,sd]);ne+=10
 rows.append(dict(path=str(path.relative_to(P)),sampled=len(sampled),persistence_checks=n,execution_checks=ne))
pd.DataFrame(rows).to_csv(P/'native_path_qa.csv',index=False)
print('scalar',n,lc,'native',pd.DataFrame(rows).sum(numeric_only=True).to_dict())
