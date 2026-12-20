import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,time,sys
from bridge import Packet,ROOT,HERE
import numpy as np
from v12_source import OriginalV12
from v16_stream_exact import StreamingV16
from v16_frozen_domain import original_frozen_mask
P=Packet()
a=OriginalV12();b=StreamingV16();P.register_reference(b)
r=np.load(ROOT/'v12_fixture_capture.npz');v=np.load(ROOT/'v16_fixture_capture.npz')
# Preserve every genuine input in independent fixtures, all original bundles.
r61err=0.;r99err=0.;stepn=0;highmask=0;worst={}
# Include actual native month-3 source frame population, not only January.
n=np.load(ROOT/'v12_native_month3_stream_exact.npz')
dc=np.concatenate([r['dc'],n['src_frame'][:,:160].reshape(-1,2,80)])
x=np.concatenate([r['features'],n['src_frame'][:,160:220]])
g=np.concatenate([r['group'],n['src_group']])
N=len(g)
for m in range(1,10):
 t=time.perf_counter();ref=a.static(m,g,dc,x);ref_time=time.perf_counter()-t
 t=time.perf_counter();z=np.array([P.r61(m,gg,dd,xx) for gg,dd,xx in zip(g,dc,x)]);new_time=time.perf_counter()-t
 er=float(np.max(abs(z-ref)));r61err=max(r61err,er)
 np.testing.assert_allclose(z,ref,rtol=1e-5,atol=8e-6)
 mask=v['mask'];p=v['p'];x99=v['x']
 # Stress-test frozen legacy upper mask bits without claiming these are real routes.
 mask=np.concatenate([mask,np.array([[1<<k,4] for k in range(9)]+[[511,0],[0,511]],'i4')])
 p=np.concatenate([p,np.full((11,2),-1,'i1')]);x99=np.concatenate([x99,x99[:11]])
 t=time.perf_counter();ref=np.stack([b.static(m,xx,mm,pp)[0] for xx,mm,pp in zip(x99,mask,p)]);rt=time.perf_counter()-t
 t=time.perf_counter();z=np.array([P.r99(m,xx,mm,pp) for xx,mm,pp in zip(x99,mask,p)]);nt=time.perf_counter()-t
 re=float(np.max(abs(z-ref)));r99err=max(r99err,re)
 np.testing.assert_allclose(z,ref,rtol=2e-5,atol=2e-5)
 # Native route packet compared to every historical actual fixture input,
 # and original 32 policies under their own independent slot clocks.
 b.reset(m);old=[];oldrows=[]
 for i,(dd,dt,tt,mm,pp,zz) in enumerate(zip(v['f']-1,v['dt'],v['t'],mask,p,ref)):
  old.append(b.policy(m,int(dd),int(dt),int(tt),mm,pp,zz));oldrows.append(b.rows[-1])
 b.reset(m)
 for i,(dd,dt,tt,mm,pp,zz) in enumerate(zip(v['f']-1,v['dt'],v['t'],mask,p,z)):
  out=P.step(b,m,int(dd),int(dt),int(tt),original_frozen_mask(mm),pp,zz)
  np.testing.assert_array_equal(out,old[i]);np.testing.assert_array_equal(b.rows[-1]['pre'],oldrows[i]['pre'])
  np.testing.assert_allclose(b.rows[-1]['branch'],oldrows[i]['branch'],rtol=2e-5,atol=2e-5);stepn+=32
 highmask+=11
 worst[m]=dict(r61_max_abs=er,r99_max_abs=re,r61_batched_numpy_s=ref_time,r61_native_single_s=new_time,r99_single_numpy_s=rt,r99_native_single_s=nt)
 print(m,er,re,flush=True)
out=dict(r61_real_fixture_rows=N*9,r99_real_fixture_rows=len(v['f'])*9,r99_mask_domain_stress_rows=highmask,exact_policy_decisions=stepn,r61_max_abs=r61err,r99_max_abs=r99err,native_r99_calls=P.lib.native_r99_calls(),native_r99_boundary_fallbacks=P.lib.native_r99_fallbacks(),per_bundle=worst)
(HERE/'packet_qc.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS',flush=True)
