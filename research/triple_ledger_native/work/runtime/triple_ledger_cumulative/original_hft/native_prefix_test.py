import pathlib,sys,numpy as np,json
D=pathlib.Path(__file__).resolve().parent
# Load the original protected functions without executing the fixture-generation loop.
s=(D/'native_cache_test.py').read_text();exec(compile(s[:s.index('# Use original archived')],str(D/'native_cache_test.py'),'exec'))
results=[]
for m in (2,3):
 z=dict(np.load(D/f'forecast_fixture_{m}.npz'));q=np.memmap(f'/mnt/data/work_route/raw/month{m:02}.bin',Q,'r')[:17558];n=int(np.searchsorted(z['f'],len(q),'left'));a=cache_hft(q,z['f'][:n],z['s'][:n],m,True);checks=0;max_error=0.;nr=0
 for fam in (7,9):
  for i in range(n):
   l,h=map(int,z[f'off{fam}'][i:i+2]);jj=z[f'j{fam}'][l:h];h=l+int(np.searchsorted(jj,len(q)-1,'left'));l1,h1=map(int,a[f'off{fam}'][i:i+2]);h1=l1+int(np.searchsorted(a[f'j{fam}'][l1:h1],len(q)-1,'left'));np.testing.assert_array_equal(z[f'j{fam}'][l:h],a[f'j{fam}'][l1:h1]);nr+=h-l
   if fam==7:
    for k in ('ch7','h7trend'):np.testing.assert_array_equal(z[k][l:h],a[k][l1:h1]);checks+=z[k][l:h].size
    a0,b0=int(z['h7off'][l]),int(z['h7off'][h]);a1,b1=int(a['h7off'][l1]),int(a['h7off'][h1]);np.testing.assert_array_equal(z['h7off'][l:h+1]-a0,a['h7off'][l1:h1+1]-a1);np.testing.assert_array_equal(z['h7act'][a0:b0],a['h7act'][a1:b1]);v,w=z['h7pred'][a0:b0],a['h7pred'][a1:b1];np.testing.assert_allclose(v,w,rtol=1e-5,atol=2e-6);max_error=max(max_error,float(np.max(np.abs(v-w),initial=0)));checks+=v.size+b0-a0
   else:
    np.testing.assert_array_equal(z['mask9'][l:h],a['mask9'][l1:h1]);checks+=z['mask9'][l:h].size
    for k in ('score9','pred9'):
     v,w=z[k][l:h],a[k][l1:h1];np.testing.assert_allclose(v,w,rtol=1e-5,atol=2e-6);max_error=max(max_error,float(np.max(np.abs(v-w),initial=0)));checks+=v.size
 results.append(dict(month=m,quotes=len(q),received_rows=nr,checks=checks,max_abs_error=max_error));print(results[-1],flush=True)
(D/'hft_prefix_receipt.json').write_text(json.dumps(dict(status='PASS',results=results),indent=2)+'\n')
