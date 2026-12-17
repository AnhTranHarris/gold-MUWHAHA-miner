import numpy as np,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;S=Path('/tmp/hg43');z=np.load(S/'v12_advice.npz');a=np.load(S/'advice.npy');v=z['contrasts'].copy();v[~z['available']]=np.nan;out=np.concatenate([a,np.broadcast_to(v[:,None,:],(len(v),7,4))],axis=2).astype('f4');np.save(S/'advice_v12.npy',out);cal=np.load(S/'AOVL30_v12/cal_1_4.npz')['R61_competing'];legacy=np.tile(np.array([0,1],'i1'),(len(v),1));g=z['groups'];k=np.flatnonzero(z['available']);
for side in (0,1):
 j=cal[g[k],side,0].astype('i4');th=cal[g[k],side,1];flip=v[k,j]*(1-2*side)>th;legacy[k[flip],side]=1-side
np.save(S/'v12_legacy.npy',legacy);print('legacy switches',np.sum(legacy[:,0]==1),np.sum(legacy[:,1]==0),'available',len(k));print('V12 calibration',cal)
