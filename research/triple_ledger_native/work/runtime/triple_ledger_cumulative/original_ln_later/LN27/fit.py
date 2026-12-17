"""All nine months of development data, deterministic day-block fit/calibration.
Next observed timestamp is label/grading metadata ONLY. Feature scanner takes no ledger.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='4'
from pathlib import Path
import json,zipfile,hashlib
import numpy as np,pandas as pd,numba as nb,lightgbm as lgb
P=Path(__file__).resolve().parent; W=P/'work';R=P/'results';Q=P.parent/'LN_FULL_RECONSTRUCTION'; PAR=P.parent/'LN26/results/full'; DT=np.dtype([('t','<i8'),('fill','<i8'),('mask','<i4'),('x','<f4',(80,))]);DAY=86400000

def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def verify():
 prov=json.loads((Q/'provenance.json').read_text());d={}
 for m in range(1,10):
  p=Q/f'month{m:02}.bin';v=sha(p);assert v==prov['months'][str(m)]['extracted_binary_sha256'];d[p.name]=v
  t=Q/f'target{m:02}.txt';d[t.name]=sha(t)
 for p in P.parent.glob('R9_*OUTCOME*20261122.zip'):
  v=sha(p);assert v==json.loads((Q/'source_pins.json').read_text())[p.name];d[p.name]=v
 z=P.parent/'LN26_CONDITIONAL_SPECIALIST_AUTHORITY_20261126.zip';d[z.name]=sha(z)
 with zipfile.ZipFile(z) as f:
  man=json.loads(f.read('MANIFEST.json'));assert f.testzip() is None and all(hashlib.sha256(f.read(n)).hexdigest()==v for n,v in man.items())
  for m in range(5,10):
   name=f'full_best_{m:02}.csv.gz';n=f'results/full/{name}';v=sha(PAR/name);assert v==man[n];d[name]=v
 (R/'source_pins.json').write_text(json.dumps(d,indent=2));print('pinned',len(d),'parent manifest',len(man),flush=True)
def target(m):
 a=np.loadtxt(Q/f'target{m:02}.txt',dtype='i8',ndmin=2)
 p=next(P.parent.glob('R9_JAN_*OUTCOME*20261122.zip' if m==1 else 'R9_FEB_SEP_*OUTCOME*20261122.zip'))
 with zipfile.ZipFile(p) as z:
  n=next(n for n in z.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'2026-{m:02}/' in n));d=pd.read_csv(z.open(n),usecols=['original_row','entry_time_msc','entry_quote_ordinal','leg']).sort_values(['entry_time_msc','entry_quote_ordinal','original_row'])
 assert np.array_equal(a[:,0],d.original_row);return a,d.leg.to_numpy('i4')
@nb.njit(cache=True)
def match(t,side,a):
 hit=np.zeros(len(a),np.bool_);mp=np.full(len(t),-1,np.int64)
 for d in (-1,1):
  i=j=0
  while i<len(t) and j<len(a):
   if side[i]!=d:i+=1;continue
   if a[j,4]!=d:j+=1;continue
   if t[i]<a[j,2]-1000:i+=1
   elif t[i]>a[j,2]+1000:j+=1
   else:hit[j]=True;mp[i]=j;i+=1;j+=1
 return hit,mp
@nb.njit(cache=True)
def timing(t,ref):
 i=j=n=0
 while i<len(t) and j<len(ref):
  if t[i]<ref[j]-1000:i+=1
  elif t[i]>ref[j]+1000:j+=1
  else:i+=1;j+=1;n+=1
 return n
@nb.njit(cache=True)
def nearest(fill,a,leg):
 y=np.zeros(len(fill),np.int8);role=np.zeros(len(fill),np.int8);idx=np.full(len(fill),-1,np.int32);j=0
 for i,t in enumerate(fill):
  while j+1<len(a) and abs(a[j+1,2]-t)<=abs(a[j,2]-t):j+=1
  if abs(a[j,2]-t)<=1000:y[i]=1 if a[j,4]>0 else 2;role[i]=1 if leg[j]==1 else 2;idx[i]=j
 return y,role,idx
# Complete day partitions, five-second embargo around day boundary; all nine months contribute to fitting.
def cal(t):return ((t//DAY)%5)==0
def fitmask(t,fill):return ~cal(t)&~cal(fill)&(t%DAY>=5000)&(t%DAY<DAY-5000)
def load(m):return np.memmap(W/f'features{m:02}.bin',dtype=DT,mode='r')
def export(mod,name):
 dd=mod.dump_model();rows=[f"{dd['num_class']} {len(dd['tree_info'])}"]
 for tr in dd['tree_info']:
  nodes=[]
  def rec(n):
   j=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
   else:
    l=rec(n['left_child']);r=rec(n['right_child']);nodes[j]=(n['split_feature'],l,r,int(n['default_left']),n['threshold'])
   return j
  rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,z)) for z in nodes)
 (R/(name+'.txt')).write_text('\n'.join(rows)+'\n');mod.save_model(str(R/(name+'.lgb')))
def train():
 verify();xs=[];ys=[];rs=[];ws=[];cov=[];rng=np.random.default_rng(2701)
 for m in range(1,10):
  b=load(m);a,leg=target(m);t=b['t'].copy();f=b['fill'].copy();flag=b['mask'].copy();assert np.all(t<f) and np.all(np.diff(t)>0)
  for n,mk in [('renewal',(flag&1)>0),('marked',(flag&2)>0),('both',(flag&3)>0)]:
   # timing ceiling and separate-side ceiling, latter permits simultaneous opposite proposals (not a policy)
   ft=f[mk];n0=timing(ft,a[:,2]);n1=sum(timing(ft,a[a[:,4]==d,2]) for d in (1,-1));cov.append(dict(month=m,clock=n,candidates=len(ft),ledger=len(a),timing_ceiling=n0,side_relaxed_ceiling=n1))
  y,role,idx=nearest(f,a,leg);mk=fitmask(t,f)&((flag&3)>0);prob=np.where(y>0,.40,1/48.);keep=mk&(rng.random(len(y))<prob);ix=np.flatnonzero(keep);xs.append(np.ascontiguousarray(b['x'][ix]));ys.append(y[ix]);rs.append(role[ix]);ws.append((1/prob[ix]).astype('f4'));print('sample',m,len(ix),int((y[ix]>0).sum()),'clock ceiling',cov[-1],flush=True)
 x=np.concatenate(xs);y=np.concatenate(ys);role=np.concatenate(rs);w=np.concatenate(ws);del xs,ys,rs,ws
 pd.DataFrame(cov).to_csv(R/'clock_reach.csv',index=False)
 base=dict(learning_rate=.12,num_leaves=23,max_depth=6,min_data_in_leaf=100,max_bin=63,num_threads=4,verbosity=-1,seed=2701,feature_fraction=.9,deterministic=True,force_col_wise=True,lambda_l2=4)
 models={}
 def fit(name,mask,label,objective,rounds):
  param=dict(base,objective=objective);param.update(num_class=3) if objective=='multiclass' else None
  m=lgb.train(param,lgb.Dataset(x[mask],label=label[mask],weight=w[mask]),num_boost_round=rounds);export(m,name);models[name]=dict(rows=int(mask.sum()),trees=m.num_trees(),positive=int((label[mask]>0).sum()),params=param);print('fit',name,models[name]['rows'],models[name]['trees'],flush=True)
 allm=np.ones(len(y),bool);fit('direct',allm,y,'multiclass',22);fit('arrival',allm,(y>0).astype('i1'),'binary',44);fit('direction',y>0,(y==1).astype('i1'),'binary',38);fit('role',y>0,(role==2).astype('i1'),'binary',30)
 (R/'fit.json').write_text(json.dumps(dict(rows=len(y),positive=int((y>0).sum()),features=80,fit='Jan-Sep days with UTC raw epoch day modulo 5 !=0, 5s day embargo, calibration remaining days; historical in-sample development',models=models),indent=2));print('fit complete',len(y),flush=True)
if __name__=='__main__':train()
