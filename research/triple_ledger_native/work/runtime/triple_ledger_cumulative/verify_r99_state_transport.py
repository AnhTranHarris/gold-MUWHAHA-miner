"""One source-based witness for the new state transport only.
Uses inherited, preserved January quote and V16 source capture. It does NOT
qualify the bounded prefix as a complete native monthly carry, does not create
book outcomes, and never fits or calibrates any head.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import json, tempfile, hashlib
import numpy as np
from r99_reciprocal_runtime import ConnectedR99V16
from r99_book_connection import R99BookConnection, SourceMath
from r99_state_transport import _payload,_restore_rows,corrected_parent,FullStateCarryStore,policy_state
from r99_month_carry import QT,NATIVE
W=Path(__file__).resolve().parent
q=np.memmap(W/'quotes.bin',QT,'r')
with np.load(W/'v16_fixture_capture.npz',allow_pickle=False) as z:
    f=z['f'];dt=z['dt'];t=z['t'];p=z['p'];mask=z['mask'];x=z['x'];y=z['y']
assert np.array_equal(q['t'][f-1],dt) and np.array_equal(q['t'][f],t)
with np.load(W/'v16_archive_union_corrected_masks.npz',allow_pickle=False) as z:
    j=np.searchsorted(z['f1'],f);assert np.array_equal(z['f1'][j],f);raw=z['mask1'][j]
source=ConnectedR99V16();X=source.static(1,x,raw,p)
for i in range(len(f)):
    source.policy(1,int(f[i]-1),int(dt[i]),int(t[i]),raw[i],p[i],X[i])
# Archived original captured labels are not native Actual/Profit/Loss records.
# Retain the genuine V16 callback state and mark only matured source labels.
for i in range(len(f)):
    if int(t[i])+32000<int(q['t'][-1]):source.teach(1,int(f[i]-1),0,y[i])
math=SourceMath();th=np.stack([source.th[m,1][9] for m in (0,1)]);fb=np.array([source.fb[m,1][9] for m in (0,1)])
# No independent native book outcomes supplied in this particular archived fixture.
c=R99BookConnection(q,1,source.rows,th,fb,[],complete_offer_journal=True,source_domain='diagnostic preserved January V16 source capture',math=math)
with tempfile.TemporaryDirectory() as tmp:
    fpath=Path(tmp)/'diagnostic.npz';np.savez_compressed(fpath,**_payload(c))
    with np.load(fpath,allow_pickle=False) as z:
        rows=_restore_rows(z);np.testing.assert_array_equal(z['records'],np.empty((0,7),'i8'))
        assert np.array_equal(z['original_policy_out'],policy_state(source.rows)['original_policy_out'])
    c2=R99BookConnection(q,1,rows,th,fb,[],complete_offer_journal=True,source_domain=c.domain,math=math)
    for name,a in _payload(c).items():np.testing.assert_array_equal(a,_payload(c2)[name])
    for mode in (0,1):np.testing.assert_array_equal(corrected_parent(c,mode),corrected_parent(c2,mode))
    store=FullStateCarryStore(Path(tmp)/'native',Path(tmp))
    try:store.commit(c,W/'quotes.bin',frontier=len(q)-1,offer_count=len(c.d),record_count=0,execution_finished=True,execution_parity=True)
    except ValueError:rejected=True
    else:raise AssertionError('diagnostic was admitted as full native month')
    assert not any(store.availability(2).values())
r=dict(status='PASS_PRESERVED_SOURCE_STATE_TRANSPORT_DIAGNOSTIC',quote_rows=len(q),received_offer_rows=len(f),policy_output_values=len(f)*32,reservation_state_values=len(f)*12,source_teacher_values=len(f)*5,source_teacher_matured=int(sum(v['mature'] for v in source.rows)),corrected_parent_values=len(f)*2,source_quote_sha256=hashlib.file_digest(open(W/'quotes.bin','rb'),'sha256').hexdigest(),full_native_carry_rejected=rejected,native_book_records_in_fixture=0,full_month_roundtrip=False,fit_called=False,residual_called=False,authority_changed=False)
(W/'r99_state_transport_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
