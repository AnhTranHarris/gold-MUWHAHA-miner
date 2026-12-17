"""Exercise original history input construction, without fitting; matured source labels only."""
import numpy as np,json
from pathlib import Path
from v14_source import OriginalV14,D
from v9_source import load
W=Path(__file__).resolve().parent;r=OriginalV14();fn=load(W/'original_v14/research.py',{'history','smp'},dict(rng=np.random.default_rng(14080),basis=r.r['basis'],labels=r.r['labels'],shadow=r.r['shadow']));a=np.fromfile(W/'v14_expected.rows',D);x=np.fromfile(W/'v14_expected.feat','f4').reshape(-1,72);p=np.load(W/'v14_fixture_capture.npz')['parent'];Z=r.static(1,a['pop'],a['mask'],x);o=r.batch(1,a,p,Z);eligible=a['dt']+35000<a['dt'][-1];receipt=[]
for mode in (0,1):
 h,co=fn['history'](a,x,p[:,mode],o[:,mode*8+4]);teach=np.stack([r.targets(pop,mask,y,oo) for pop,mask,y,oo in zip(a['pop'],a['mask'],np.c_[a['valid'],a['y']],o)]);shadow=r.r['shadow'](a,p[:,mode]);sh=eligible&(a['t']+64000<a['dt'][-1]);v=a['valid']>0
 for s in (0,1):
  trig=((a['mask']>>(6*s))&63)>0;ids=np.r_[np.flatnonzero(eligible&trig&(a['pop']==3)),np.flatnonzero(eligible&(~trig|(a['pop']!=3)))];ac=np.flatnonzero(eligible&(o[:,mode*8+4]==s));vi=np.flatnonzero(eligible&(o[:,mode*8+4]>=0)&v&(a['y'].max(1)>0)&(a['y'][:,0]!=a['y'][:,1]));b=72+103*s;j=16+10*mode
  ex=(Z[ids,b:b+103],teach[ids,3+7*s:9+7*s],Z[ac,b:b+103],teach[ac,j+2+3*s:j+5+3*s],Z[vi,b:b+103],(teach[vi,j+9]==s).astype('f4')[:,None]);
  for aa,bb in zip(h[s],ex):np.testing.assert_array_equal(aa,bb)
  receipt.append(dict(schedule=mode,side=s,probe=len(ids),selected=len(ac),unique_positive=len(vi)))
 np.testing.assert_array_equal(co[0],Z[eligible,278:351]);np.testing.assert_array_equal(co[1],shadow[eligible]);receipt.append(dict(schedule=mode,shadow_source_rows=int(eligible.sum()),shadow_maturity_eligible=int(sh.sum()),unavailable_at_bounded_frontier=int((eligible&~sh).sum())))
(W/'v14_fit_contract_receipt.json').write_text(json.dumps(dict(status='PASS',contracts=receipt,fit_called=False,scope='Original sampled history construction on bounded complete source fixture; source shadow labels with insufficient received horizon remain withheld in native interface.'),indent=2)+'\n');print('V14 original fitting-input contracts passed',receipt)
