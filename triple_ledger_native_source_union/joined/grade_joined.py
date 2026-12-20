"""Exact same raw quote fixture and original reference packet comparison."""
import json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'tl_native_source_routes'
DT=np.dtype([('d','<i8'),('t','<i8'),('previous','<i8'),('broad','<i4'),('clock','<i4'),('current','<i4'),('age','<i4'),('group','<i4'),('source','<i4'),('hash','<u8')])
ORIG=np.dtype([('d','<i8'),('t','<i8'),('source','<i4'),('mask','<i4',(2,)),('parent','<i4',(2,)),('policy','<i4',(32,)),('value','<f4',(3,2,56)),('valid','u1',(3,2,56)),('pad','u1',(4,))])
assert DT.itemsize==56 and ORIG.itemsize==1848, (DT.itemsize,ORIG.itemsize)
results=[]
for m,offset,n in [(2,3000000,12000),(9,5015135,8000)]:
 prefix=f'm{m:02}_{offset}_{n}'
 s=HERE/(prefix+'_joined')
 # Compiled independent scan from the exact prior two broad clocks.
 r=np.fromfile(HERE/(prefix+'.clock'),'<i8').reshape(-1,4)
 x=np.fromfile(str(s)+'.events',DT);o=np.fromfile(str(s)+'.originals',ORIG)
 b=x[(x['broad']!=0)|(x['clock']!=0)]
 np.testing.assert_array_equal(np.column_stack([b[k] for k in ('d','t','broad','clock')]),r)
 assert np.all(np.diff(x['d'])>0)
 baseline=np.load(PARENT/(prefix+'_native.npz'));cur=np.load(str(s)+'.npz')
 for k in baseline.files:
  if k=='adviser_values':np.testing.assert_allclose(baseline[k],cur[k],rtol=0,atol=5e-6,equal_nan=True)
  else:np.testing.assert_array_equal(baseline[k],cur[k],err_msg=k)
 np.testing.assert_array_equal(o['d'],cur['d']);np.testing.assert_array_equal(o['t'],cur['dt'])
 np.testing.assert_array_equal(o['mask'],cur['raw_mask']);np.testing.assert_array_equal(o['parent'],cur['p'])
 np.testing.assert_array_equal(o['policy'],cur['original_policy_out'])
 np.testing.assert_array_equal(o['valid'],cur['adviser_valid'])
 np.testing.assert_allclose(o['value'],cur['adviser_values'],rtol=0,atol=0,equal_nan=True)
 np.testing.assert_array_equal(x['d'][x['current']==1],o['d'])
 # Context points strictly backward, within 120 seconds and to actual source publication.
 last={int(row['d']):int(row['t']) for row in o}
 for row in x:
  d,t,p,age=map(int,(row['d'],row['t'],row['previous'],row['age']))
  if p!=-1:assert p<d and p in last and 0<=age==t-last[p]<=120000
  else:assert age==-1
  assert row['source']>0 if row['current'] else row['source']==0
 rec=json.loads(s.with_suffix('.json').read_text())
 rec['paired_original_trade_records_exact']=len(cur['engine_5'])
 rec['broad_clock_exact']=True
 rec['published_original_policy_decisions_exact']=int(o.size*32)
 rec['valid_original_adviser_fields_exact']=int(o['valid'].sum())
 results.append({k:rec[k] for k in ('processed_quotes','broad_offers','source_offers','overlap','union_offers','prior_context_offers','entries','wall_s','qps','native_plane_s','paired_original_trade_records_exact','broad_clock_exact','published_original_policy_decisions_exact','valid_original_adviser_fields_exact')})
(HERE/'grade.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
