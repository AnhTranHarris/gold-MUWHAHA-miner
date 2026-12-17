import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json, numpy as np
from v17_source import OriginalV17,D,NAMES,WIDTH,ROOT
r=OriginalV17();rows=np.fromfile(ROOT/'v14_expected.rows',D);geo=np.fromfile(ROOT/'v14_expected.feat','f4').reshape(-1,72);top=np.fromfile(ROOT/'v15_expected.top','f4').reshape(-1,84);reg=np.fromfile(ROOT/'v17_expected.reg','f4').reshape(-1,84);p=np.full((len(rows),2),-1,'i4');ar=np.load(ROOT/'v16_archive_union_fixture.npz');i=np.searchsorted(rows['f'],ar['f']);assert np.array_equal(rows['f'][i],ar['f']);p[i]=ar['p'];a=dict(dt=rows['dt'].copy(),t=rows['t'].copy(),f=rows['f'].copy(),p=p,y=np.column_stack([rows['valid'],rows['y']]).astype('i4'),pop=rows['pop'].copy(),x=np.column_stack([geo,top]));rec=[]
for m in range(1,10):
 z=r.static(m,geo,top,reg,a['pop']);o=r.batch(m,a,z);r.slots.fill(-1);step=np.stack([r.admit(m,int(d),int(t),p0,x) for d,t,p0,x in zip(a['dt'],a['t'],p,z)]);np.testing.assert_array_equal(o,step)
 # Independent per-row inference and entire sequential state route.
 z1=np.vstack([r.static(m,g,t,h,[pop]) for g,t,h,pop in zip(geo,top,reg,a['pop'])]);np.testing.assert_allclose(z1,z,rtol=3e-5,atol=3e-5);r.slots.fill(-1);oo=np.stack([r.admit(m,int(d),int(t),p0,x) for d,t,p0,x in zip(a['dt'],a['t'],p,z1)]);np.testing.assert_array_equal(oo,o)
 branch=[r.branch(m,a,z,mode) for mode in range(2)];assert np.array_equal(branch[0][:,-1],o[:,5]) and np.array_equal(branch[1][:,-1],o[:,22]);changes=np.count_nonzero(o!=np.repeat(p,17,axis=1),axis=0)
 rec.append(dict(month=m,rows=len(z),static_comparisons=int(z.size),admission_comparisons=int(o.size),nonfallback_variants=int(sum((~r.fb[mode,m]).sum() for mode in (0,1))),changed_outputs=changes.tolist(),max_abs_float_error=float(np.max(np.abs(z1-z)))));print(rec[-1]['month'],rec[-1]['max_abs_float_error'],sum(changes),flush=True)
(ROOT/'v17_frozen_contract_receipt.json').write_text(json.dumps(dict(status='PASS',source='January recorded raw prefix features; later-month original frozen banks/calibrations exercised with same quote geometry and timing; not later-month market replay',months=rec,fit_called=False),indent=2)+'\n')
