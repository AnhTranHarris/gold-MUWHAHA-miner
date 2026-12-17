"""Original observed payload invariance and uncalled fitting-argument contracts."""
import inspect,json,numpy as np
from v21_source import OriginalV21,BUY,SELL,ROOT
from v9_source import load

def main():
 a=np.load(ROOT/'observed_fixture_capture.npz');m=a['metadata'];X=a['features'];raw=a['raw'];y=a['payload'];cols=a['payload_indices'];r=OriginalV21();env=load(ROOT/'original_observed'/'observed_path_and_gram.py',{'observed_payload','fit_actual_forest','fit_actual_mixture'},{'v21_env':lambda:r.r});res=[]
 for s in (0,1):
  i=m[:,4]==s;rr=raw[i];yy=y[i];z=np.zeros((len(rr),24),'f4');z[:,12*s:12*s+12]=rr;z[:,12*(1-s):12*(1-s)+12]=1e6;np.testing.assert_array_equal(r.r['payload'](z)[:,cols[i][0]],yy);z[:,12*(1-s):12*(1-s)+12]=-1e6;np.testing.assert_array_equal(r.r['payload'](z)[:,cols[i][0]],yy)
  for k,name,ix,n,seed in [(0,'duration',np.arange(60),64,21107),(1,'joint',np.arange(166),96,21207),(2+s,'side_forest',BUY if s==0 else SELL,None,21307+100*s)]:
   x=X[i][:,ix]
   if n is not None:inspect.signature(env['fit_actual_mixture']).bind(x,yy,seed,n);p=r.r['mix_pred'](x,r.bank[7][k])
   else:inspect.signature(env['fit_actual_forest']).bind(x,rr,yy,s,seed);p=r.r['forest_pred'](x,r.bank[7][k])
   assert p.shape==(len(x),32) and np.isfinite(p).all();res.append(dict(side=s,model=name,rows=len(x),input_width=len(ix),observed_target_width=13,frozen_arithmetic_coordinates=len(x)*32,fit_called=False))
 (ROOT/'observed_frozen_receipt.json').write_text(json.dumps(dict(status='PASS',bindings=res,opposite_side_invariance=True,actual_fixed_30s_targets=0,fit_called=False,scope='Original frozen prediction arithmetic witness only; no observed-side fitted model or authority'),indent=2)+'\n');print('observed selected-side invariance and fitting contracts PASS')
if __name__=='__main__':main()
