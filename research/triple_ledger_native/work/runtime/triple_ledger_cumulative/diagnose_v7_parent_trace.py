"""Source replay diagnostic only. Source StreamBook is local, discarded, no fit, no saved model changes.
Compare same canonical prefix with and without original causal streaming state.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import ctypes as C, numpy as np, pandas as pd, json, zipfile,io
from pathlib import Path
from v7_source import OriginalV7
W=Path(__file__).resolve().parent;os.chdir(W)
P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
z=np.load('v7_parent_trace.npz');base=np.load('v10_fixture_capture.npz');f=z['f'];old=base['r'];assert np.array_equal(f,old['f']);a=z['v6'].copy();b=z['v7'].copy();l6=z['final6'];l7=z['final7'];r=old.copy();r['p']=a[:,443:455];r['group']=a[:,455:460];r['base_side']=r['p'][:,0]>.5;r['sel']=(l6[:,0]>=0);r['y']=old['y'];r['valid']=old['valid'];feat=np.ascontiguousarray(a[:,389:443],'f4');r=np.ascontiguousarray(r);N=len(r)
# Reference fixed selection is the final original v4 source schedule, not V7 signed-score surrogate.
U=np.dtype([('side','i4'),('score','f4'),('actual','f4'),('virt','f4')]);source=C.CDLL(str(W/'v6_source_replay_diagnostic.so')).diagnostic;source.argtypes=[P,P,I,P];source.restype=I
out=np.empty((N,16),U);assert source(ptr(r),ptr(feat),N,ptr(out));new=out.view('f4').reshape(N,64).copy();new[:,::4]=out['side'];
# Actual source V7 receives original V6 selected states, and independent causal geometry.
# Capture already preserves raw context, not any historical directions.
raw=np.zeros((N,30),'f8');raw[:,21:29]=b[:,258:266];geo=b[:,66:258].astype('f4');a[:,460:]=new
v7=OriginalV7(W/'original_v7');h=v7.calculate(raw,a,geo);nh=np.ascontiguousarray(h[:,278:292],'f4');bh=np.ascontiguousarray(h[:,292:306],'f4');pa=np.ascontiguousarray(out[:,10]);ba=np.ascontiguousarray(out[:,8]);F=C.CDLL(str(W/'v7_policy.so')).aovl7_policy_received;F.argtypes=[P,P,P,P,P,I,P];F.restype=I
new7=np.empty((N,96),'f4');buf=np.empty(96,'f4');
for i in range(N):
 assert F(ptr(r),ptr(nh),ptr(bh),ptr(pa),ptr(ba),i+1,ptr(buf));new7[i]=buf
expired=r['t']-r['dt']>2000;new7[expired,::4]=-1
with zipfile.ZipFile('/mnt/data/AOVL30_v7_asymmetric_corrective_research.zip') as zz:
 x=pd.read_csv(io.BytesIO(zz.read('AOVL30_v7/actual_01.csv.gz')),compression='gzip');y=np.load(io.BytesIO(zz.read('AOVL30_v7/R23_actual_book.npz')))['m01'];
 refs=[dict(zip(x.fill_ordinal,x.executed_side)),dict(zip(y['fill_ordinal'],y['side']))]
arch=np.array([[v.get(int(k),-1) for v in refs] for k in f],'i4');locked=l7[:,[12,60]].astype('i4');restored=new7[:,[12,60]].astype('i4');
# Compare both side and admission on the full native canonical prefix; report per schedule.
res=dict(status='DIAGNOSTIC_ONLY',rows=N,reference='Original V7 R19_tree and R23_broad_tree archived modeled execution books',training_lock_unchanged=True,fit_called=False,ephemeral_source_stream_state_replayed=True,locked_mismatches=np.sum(locked!=arch,axis=0).tolist(),source_stream_mismatches=np.sum(restored!=arch,axis=0).tolist(),locked_admission_mismatches=np.sum((locked>=0)!=(arch>=0),axis=0).tolist(),source_stream_admission_mismatches=np.sum((restored>=0)!=(arch>=0),axis=0).tolist(),eight_v16_rows=[])
for k in (1212,1860,5231,5813,8270,10281,13939,14647):
 i=int(np.flatnonzero(f==k)[0]);res['eight_v16_rows'].append(dict(fill=k,locked=locked[i].tolist(),source_stream=restored[i].tolist(),archived=arch[i].tolist()))
print(json.dumps(res,indent=2));Path('v7_parent_source_diagnostic.json').write_text(json.dumps(res,indent=2)+'\n')
