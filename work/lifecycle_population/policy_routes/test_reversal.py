"""Selected-trade delayed feedback, closely-spaced quote ordinals, and two-stream
native-before-event tie order with one-quote rollback."""
import os,sys
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_ROUTE_PARITY']='1'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative';sys.path[:0]=[str(D.parent),str(W),str(D.parent.parent/'native_profit_baseline/wu02')]
import numpy as np
from policy_routes import direct as q
from v9_source import OriginalV9,ROW
from v10_source import OriginalV10
from v11_source import OriginalV11
from v11_event_source import OriginalEvents,E
rng=np.random.default_rng(84190);N=320
r=np.zeros(N,ROW);r['f']=np.arange(1,N+1);r['dt']=1767315600000+np.arange(N)*2100;r['t']=np.maximum.accumulate(r['dt']+rng.integers(0,2600,N));r['group']=rng.integers(1,263,(N,5));r['p']=rng.uniform(.15,.95,(N,12));r['sel']=rng.integers(0,2,N);r['base_side']=rng.integers(0,2,N);r['valid']=rng.integers(0,2,N);r['y']=rng.integers(-240,310,(N,2))
p9=rng.integers(-1,2,(N,2),dtype='i4');s9=rng.uniform(-.3,1.1,(N,40));path=rng.integers(0,30000,(N,2,4),dtype='i4')
p10=rng.uniform(-1,1,(N,4)).astype('f4');p10[:,::2]=p9;s10=rng.uniform(-.3,1.2,(N,244)).astype('f4')
for m in (0,1):s10[:,122*m+120:122*m+122]=rng.integers(0,2,(N,2))
p11=rng.uniform(-1,1,(N,10)).astype('f4');s11=rng.uniform(-.3,1.2,(N,32)).astype('f4')
for m in (0,1):
 p11[:,5*m]=p9[:,m];p11[:,5*m+4]=rng.integers(-1,2,N);s11[:,16*m:16*m+5]=rng.integers(0,2,(N,5));s11[:,16*m+12:16*m+16]=rng.integers(0,256,(N,4))
v9=OriginalV9(W/'original_v9');v10=OriginalV10(W/'original_v10');v11=OriginalV11(W/'original_v11');ev=OriginalEvents(W/'original_v11')
e=np.zeros(N//2,E);e['f']=r['f'][1::2];e['dt']=r['dt'][1::2];e['t']=r['t'][1::2];e['reason']=rng.integers(1,4,len(e));ns=rng.uniform(.2,.9,(N,8)).astype('f4');es=rng.uniform(.2,.9,(len(e),12)).astype('f4')
for m in (0,1):ns[:,4*m]=rng.integers(0,2,N);ns[:,4*m+1]=rng.integers(-1,2,N);es[:,6*m:6*m+6:2]=rng.integers(0,2,(len(e),3))
def recv(i,mut):
 a=r[:i+1].copy();a['t'][-1]=a['dt'][-1];mask=a['t']+32000>a['dt'][-1];a['valid'][mask]=1;a['y'][mask]=mut
 b=path[:i+1].copy();b[mask]=mut
 return a,b
for m in (2,5,9):
 for i in range(2,N,2):
  for j in (i,i-1,i):
   a,b=recv(j,99999 if j==i else -99999)
   q.v9(v9,m,a,p9[:j+1],s9[:j+1],b);q.v10(v10,m,a,p10[:j+1],s10[:j+1]);q.v11(v11,m,a,p11[:j+1],s11[:j+1])
   # native current row, event observed through decision frontier
   ne=int(np.searchsorted(e['f'],a['f'][-1]-1,'right'))
   q.events(ev,m,a,e[:ne],ns[:j+1],es[:ne],0)
   if j%2==1:
    # event current same potential fill; native current not yet committed
    ee=e[:ne+1].copy();ee['t'][-1]=ee['dt'][-1]
    q.events(ev,m,r[:j],ee,ns[:j],es[:ne+1],1)
 print('PASS reversed frontier and poisoned future witnesses bundle',m,flush=True)
print(dict(q.STATS),flush=True)
