
from pathlib import Path
import numpy as np,pandas as pd,ctypes as C,zipfile,io,subprocess,hashlib
P=Path(__file__).resolve().parent;R=P.parent;W=Path('/tmp/hg49')
Q=Path('/tmp/hg_entryfix/raw/month04.bin')
assert hashlib.file_digest(Q.open('rb'),'sha256').hexdigest()=='ab76bec19e51fd8fefbaec4487cc43c84068738e56a5de1e6b4c0531d3ea77fe'
q=np.memmap(Q,dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r')
T=np.fromfile(W/'in04.bin','i8').reshape(-1,8)
subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(P/'latency_witness.cpp'),'-o',str(W/'latency.so')],check=True)
L=C.CDLL(str(W/'latency.so'));L.scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p];L.scan.restype=C.c_int
Y=np.empty((len(T),2,4,13),'i4');assert L.scan(q.ctypes.data,len(q),T.ctypes.data,len(T),Y.ctypes.data)==1
np.savez_compressed(P/'april_latency_witness.npz',fill=T[:,0],out=Y)
z=np.load(R/'hg_loss_focus46'/'derived_paths/m04.npz');np.testing.assert_array_equal(z['fill'],T[:,0]);good=z['paths'][:,2,0]>0;a=Y[np.arange(len(T)),T[:,2]]
Z=zipfile.ZipFile(next(R.glob('*Daily_Reset_Survivability*.zip')))
risk=pd.read_csv(io.BytesIO(Z.read('daily_risk.csv')));reqs=[]
for date in risk[risk.month==4].date:
 rec=np.load(io.BytesIO(Z.read(f'evidence/m04_100_500_0/{date}/Clean_V5.npz')));o=rec['o'];ok=o[:,14]>0;o=o[ok];reqs.append(np.column_stack([rec['f'][ok],o[:,2],o[:,3],o[:,1],o[:,5],rec['s'][ok],o[:,16]]))
r=np.concatenate(reqs);r=r[np.argsort(r[:,0],kind='stable')];np.testing.assert_array_equal(r[:,0],T[:,0]);np.testing.assert_array_equal(r[:,4],T[:,5])
k=r[:,1]>=0;mark=np.zeros(len(T),dtype='i8');mark[k]=np.where(T[k,2],q['b'][T[k,0]]-q['a'][r[k,1]]-2,q['b'][r[k,1]]-q['a'][T[k,0]]-2)*T[k,4]
rows=[]
for l,ms in enumerate([0,250,1000,2000]):
 for c,mask in [('loss',T[:,5]<0),('win',T[:,5]>0),('flat',T[:,5]==0)]:
  b=good&mask
  for h,confirm in enumerate([250,500,1000]):
   available=a[:,l,4+3*h]>=0;val=a[:,l,3+3*h]*T[:,4];actual=T[:,5]
   rows.append(dict(latency_ms=ms,confirmation_ms=confirm,cohort=c,covered=int(b.sum()),best_executable_positive=int((b&(a[:,l,0]>0)).sum()),trigger_settled=int((b&available).sum()),trigger_positive=int((b&available&(val>0)).sum()),trigger_nonpositive=int((b&available&(val<=0)).sum()),trigger_net_cents=int(val[b&available].sum()),actual_net_on_triggered_cents=int(actual[b&available].sum()),fixed_schedule_delta_cents=int((val[b&available]-actual[b&available]).sum())))
pd.DataFrame(rows).to_csv(P/'april_latency_grades.csv',index=False)
pd.DataFrame([dict(cohort=c,covered=int((good&mask).sum()),observed_request=int((good&mask&k).sum()),positive_at_observed_request=int((good&mask&k&(mark>0)).sum()),nonpositive_at_observed_request=int((good&mask&k&(mark<=0)).sum())) for c,mask in [('loss',T[:,5]<0),('win',T[:,5]>0),('flat',T[:,5]==0)]]).to_csv(P/'april_request_grade.csv',index=False)
