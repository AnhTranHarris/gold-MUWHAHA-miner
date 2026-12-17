"""Compare every original V16 variant/branch to the pinned compiled source.
Use original quote-ordered full offer populations and frozen model features.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import sys,json
from pathlib import Path
import numpy as np
from v16_stream_exact import StreamingV16
W=Path(__file__).resolve().parent;D=Path(sys.argv[1]);a=StreamingV16();results=[]
for m in map(int,sys.argv[2:] or range(1,10)):
 z=np.load(W/'v16_archive_union_all_months.npz');q={k:z[k+str(m)] for k in ('f','p','mask')};tape=np.memmap(W.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');q['dt']=tape['t'][q['f']-1];q['t']=tape['t'][q['f']];n=len(q['f']);q['x']=np.memmap(D/f'x{m}.bin','f4','r').reshape(n,140);q['y']=np.memmap(D/f'y{m}.bin','i4','r').reshape(n,5);q['mask']=np.ascontiguousarray(q['mask'],'i4');q['p']=np.ascontiguousarray(q['p'],'i1');Z=np.empty((n,790),'f4')
 for lo in range(0,n,2048):
  j=slice(lo,min(lo+2048,n));Z[j]=__import__('v16_source').OriginalV16.static(a,m,q['x'][j],q['mask'][j],q['p'][j])
 expected=a.batch(m,q,Z);branch=np.column_stack([a.branch(m,q,Z,mode) for mode in range(2)]);a.reset(m);got=np.empty_like(expected)
 for i in range(n):got[i]=a.step_legacy(m,int(q['f'][i])-1,int(q['dt'][i]),int(q['t'][i]),q['mask'][i],q['p'][i],Z[i]);a.teach(m,int(q['f'][i])-1,0,q['y'][i])
 np.testing.assert_array_equal(got,expected)
 for i in range(n):np.testing.assert_array_equal(a.teach(m,int(q['f'][i])-1,1,q['y'][i]),branch[i])
 results.append(dict(month=m,rows=n,policy_coordinates=n*32,branch_coordinates=n*22,disagreements=0));print(results[-1],flush=True);del Z,expected,branch,got;a.reset(0)
(W/'v16_stream_full_source_receipt.json').write_text(json.dumps(dict(status='PASS',results=results,fit_called=False),indent=2)+'\n')
