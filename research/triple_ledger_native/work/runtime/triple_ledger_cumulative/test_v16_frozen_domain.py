"""Verify exact original frozen-domain projection and original-head parity.
No model update. All archived masks verified; numerical comparisons use authentic
source features generated in the earlier nine-month Gram replay.
"""
import os,json,sys
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from v16_source import OriginalV16
from v16_frozen_domain import FrozenV16Domain,original_frozen_mask,validated_mask
W=Path(__file__).resolve().parent; T=Path(sys.argv[1]);old=np.load(W/'v16_archive_union_all_months.npz');new=np.load(W/'v16_archive_union_corrected_masks.npz');a=OriginalV16();b=FrozenV16Domain();rows=[]
for m in range(1,10):
 mask=new[f'mask{m}'];legacy=old[f'mask{m}'];p=new[f'p{m}'];N=len(mask);np.testing.assert_array_equal(original_frozen_mask(mask),legacy);assert np.array_equal(p,old[f'p{m}'])
 X=np.memmap(T/f'x{m}.bin','f4','r').reshape(N,140);affected=np.flatnonzero(np.any(mask!=legacy,axis=1));# equally spaced original and affected rows; no outcome selection
 ids=np.unique(np.r_[np.linspace(0,N-1,64,dtype='i8'),affected[np.linspace(0,len(affected)-1,min(128,len(affected)),dtype='i8')] if len(affected) else []]).astype('i8')
 xx=np.asarray(X[ids]);ma=mask[ids];pp=p[ids];za=a.static(m,xx,legacy[ids],pp);zb=b.static(m,xx,ma,pp);np.testing.assert_array_equal(za,zb)
 for s in (0,1):
  np.testing.assert_array_equal(b.corrected_basis(xx,ma,s),a.r['basis']({'x':xx,'mask':ma},s))
 # Original policy receives the same historical mask and frozen basis, independent of true provenance.
 raw=np.memmap(W.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin',dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r');f=new[f'f{m}'][ids];dt=np.ascontiguousarray(raw['t'][f-1]);t=np.ascontiguousarray(raw['t'][f]);
 for j in range(len(ids)):
  pa=a.policy(m,int(f[j])-1,int(dt[j]),int(t[j]),legacy[ids[j]],pp[j],za[j]);pb=b.policy(m,int(f[j])-1,int(dt[j]),int(t[j]),ma[j],pp[j],zb[j]);np.testing.assert_array_equal(pa,pb)
 rows.append(dict(month=m,mask_rows=N,affected_rows=len(affected),sampled_source_records=len(ids),frozen_coordinate_checks=int(za.size),policy_checks=32*len(ids),corrected_basis_checks=478*len(ids)));print(rows[-1],flush=True)
for x in ([0,0],[-128,0],[512,0],[1.0,0]):
 try:validated_mask(x)
 except ValueError:continue
 raise AssertionError('invalid native mask accepted')
r=dict(status='PASS_EXPLICIT_FROZEN_DOMAIN_PROJECTION',months=rows,totals={k:sum(z[k] for z in rows) for k in ('mask_rows','affected_rows','sampled_source_records','frozen_coordinate_checks','policy_checks','corrected_basis_checks')},new_fits=0,authority_changed=False,scope='All historical mask encodings reproduced exactly from correct identities; sampled frozen numerical/policy parity on genuine original source features. Corrected-model training and autonomous performance not qualified.')
(W/'v16_frozen_domain_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['totals'],flush=True)
