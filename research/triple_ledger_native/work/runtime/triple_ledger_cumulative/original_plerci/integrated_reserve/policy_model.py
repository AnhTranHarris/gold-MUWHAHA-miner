"""Separate market proximity from policy-sensitive reserve proximity; predict paired downstream tails."""
from pathlib import Path
import os,ctypes as C
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parent;ROOT=Path(os.getenv('POLICY_SUPPORT','/mnt/data/plerci_cold'));lib=C.CDLL(str(D/'policy_transport.so'));lib.conditional.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_double,C.c_double,C.c_void_p];lib.conditional.restype=C.c_int
COLS=np.array([1,2,3,4,5,6,11,12,18,19,20,21,23,24,26,45,46,50,51,55,56])
def read_support(name):
 p=ROOT/name
 if not p.exists():p=D/'policy_support'/(name+'.gz')
 return pd.read_csv(p)
def util(x):return np.where(x>=0,np.log1p(np.maximum(x,0)),x)
class Conditional:
 def __init__(self,m):
  cut=int(pd.Timestamp(f'2026-{m:02}-01',tz='UTC').timestamp()*1000);a=pd.concat([read_support(f'enriched_{k:02}.csv') for k in range(2,min(m,6))]+[read_support('stress_enriched.csv')],ignore_index=True);a=a[a.maturity<cut].copy();self.n=len(a);self.max_maturity=int(a.maturity.max());assert self.max_maturity<cut
  self.models={};self.queries=0
  for act in (1,2):
   for side in (0,1):
    b=a[(a.act==act)&(a.x0==side)]
    if len(b)<16:continue
    X=b[[f'x{k}' for k in COLS]].to_numpy('f8');ct=np.median(X,axis=0);sc=np.maximum(np.quantile(X,.75,axis=0)-np.quantile(X,.25,axis=0),np.maximum(.2*X.std(0),.05));Z=np.ascontiguousarray((X-ct)/sc);g=np.ascontiguousarray(b.month*1000000+b.first_id,'i8');day=np.ascontiguousarray(b.ms//86400000,'i8');Y=np.ascontiguousarray(np.column_stack([b.base_parent_reserve-b.x7,b.alt_parent_reserve-b.x7,b.d_net,b.d_min_equity,b.d_late,b.d_negative,util(b.alt_terminal_reserve)-util(b.base_terminal_reserve),b.d_chain_deficit,b.x7,b.base_chain_deficit,b.alt_chain_deficit,b.base_chain_count,b.alt_chain_count,b.base_no_later_admission,b.alt_no_later_admission,b.base_parent_late,b.alt_parent_late]),'f8');self.models[act,side]=(ct,sc,cKDTree(Z),g,day,Y)
 def predict(self,x,act):
  mod=self.models.get((act,int(x[0])))
  if mod is None:return None
  ct,sc,tree,g,day,Y=mod;k=min(256,len(Y));ds,ix=tree.query((x[COLS]-ct)/sc,k=k,workers=1);ds=np.ascontiguousarray(ds/np.sqrt(len(COLS)),'f8');ix=np.ascontiguousarray(ix,'i4');out=np.empty(22,'f8');reserve=float(x[7]);scale=1.+abs(reserve);lib.conditional(ix.ctypes.data,ds.ctypes.data,k,g.ctypes.data,day.ctypes.data,Y.ctypes.data,reserve,scale,out.ctypes.data);self.queries+=1;return out
 @staticmethod
 def gate(p,sequence=False):
  if p is None:return False
  support=p[19]>=16 and p[20]>=4 and p[21]<=2
  risk=p[4]>=-1e-9 and p[5]<=1e-9 and p[6]<=1e-9 and p[8]<=1e-9 and p[10]<=1e-12
  benefit=(p[2]>0 and p[3]>=0 and p[9]>=0) or (p[9]>0 and p[3]>0 and p[7]>0)
  if sequence:risk=risk and p[11]<=p[12]+1e-12 and p[13]<=1e-12 and p[14]<=1e-12 and p[18]<=p[17]+1e-9
  return support and risk and benefit
