"""Read original R1 quote observers unchanged; selectively score only causal snapshot
clocks required by frozen cooperative event candidates. Query schedule is not an input
feature; all intervening quotes are processed in exact order. No labels read here."""
import pathlib,sys,subprocess,concurrent.futures,json
import numpy as np,pandas as pd
P=pathlib.Path(__file__).resolve().parent; Q=P.parent/'LN_FULL_RECONSTRUCTION';C=P.parent/'LN_COOP';sys.path.insert(0,str(C))
from router import prepare
D=P/'work';D.mkdir(exist_ok=True)
SD=np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(4,))]);QDT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);CFG=json.loads((Q/'trained/selected.json').read_text());names=['LN04_R1','LN12_R1']
def schedule(m):
 r=prepare(m);t=r['t'];q=np.memmap(Q/f'month{m:02}.bin',dtype=QDT,mode='r');qt=q['t'];grid=qt//250;idx=np.r_[0,np.flatnonzero(grid[1:]!=grid[:-1])+1];times=qt[idx];times=times[times<qt[-1]];assert np.all(np.diff(times)>0);qset=[]
 for dt in [0,1000,5000]:
  i=np.searchsorted(times,t-dt,side='right')-1;qset.append(times[i[i>=0]])
 qs=np.unique(np.concatenate(qset));np.savetxt(D/f'query{m:02}.txt',qs,fmt='%d');return len(qs)
def one(m):
 n=schedule(m);dst=D/f'raw{m:02}.bin'
 with open(dst,'wb') as f:subprocess.run([str(P/'query_score'),str(Q/f'month{m:02}.bin'),'score',str(Q/'trained/LN04_R1.txt'),str(Q/'trained/LN12_R1.txt'),str(D/f'query{m:02}.txt')],stdout=f,check=True)
 a=np.memmap(dst,dtype=SD,mode='r');assert len(a)==n and np.all(a['t']==np.loadtxt(D/f'query{m:02}.txt',dtype='i8'))
 for j,name in enumerate(names):
  d=pd.read_csv(Q/'trained'/f'{name}_proposals_{m:02}.csv.gz');i=np.searchsorted(a['t'],d.decision_time_msc.to_numpy('i8'));p=a['p'][i,2*j:2*j+2];assert np.array_equal(a['t'][i],d.decision_time_msc) and np.array_equal(a['fill'][i],d.fill_time_msc) and np.array_equal(np.where(p[:,0]>=p[:,1],1,-1),d.side) and np.all(p.max(1)>=CFG[name]['hi']-1e-7)
 print('selective R1 scores',m,n,'active proposals verified',flush=True)
def features(r,m):
 t=r['t'];d=r['side'];a=np.memmap(D/f'raw{m:02}.bin',dtype=SD,mode='r');at=a['t'];parts=[]
 for j,name in enumerate(names):
  h=CFG[name]['hi']
  def get(q):
   i=np.searchsorted(at,q,side='right')-1;valid=i>=0;i=np.maximum(i,0);p=np.array(a['p'][i,2*j:2*j+2],dtype='f4');p[~valid]=0;return np.where(d>0,p[:,0],p[:,1])/h,np.where(d>0,p[:,1],p[:,0])/h,np.where(valid,q-at[i],60000),valid
  s0,o0,age,v=get(t);s1,o1,_,_=get(t-1000);s5,_,_,_=get(t-5000);parts.append(np.column_stack([s0,o0,s0-s1,o0-o1,s0-s5,np.log1p(age/1000),v]).astype('f4'))
 return np.column_stack(parts)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:list(e.map(one,range(5,10)))
