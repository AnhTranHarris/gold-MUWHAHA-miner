"""Original V15 history, state table and cohort input contracts without fitting."""
from pathlib import Path
import numpy as np,json
from v15_source import OriginalV15,D
from v9_source import load
W=Path(__file__).resolve().parent;r=OriginalV15();fn=load(W/'original_v15/research.py',{'hist','sample'},dict(ca=r.r['ca'],eligible=r.r['eligible'],features=r.r['features'],labels=r.r['labels']));a=np.fromfile(W/'v14_expected.rows',D);x=np.fromfile(W/'v14_expected.feat','f4').reshape(-1,72);z=np.fromfile(W/'v15_expected.top','f4').reshape(-1,84);p=np.load(W/'v15_parent_fixture_1.npz')['p'];Z=r.static(1,a['pop'],a['mask'],a['pad'],x,z);o=r.batch(1,a,p,Z);elig=a['dt']+125000<a['dt'][-1];eligible35=a['dt']+35000<a['dt'][-1];rec=[];teach=np.stack([r.targets(pop,mask,old,y,oo) for pop,mask,old,y,oo in zip(a['pop'],a['mask'],a['pad'],np.c_[a['valid'],a['y']],o)])
for mode in (0,1):
 b=np.ascontiguousarray(p[:,mode],'i1');own=o[:,12*mode+3];h,cs=fn['hist'](a,x,z,b,own,1,mode);co=r.r['ca'](a,b);e=r.r['eligible'](a,1);valid=a['valid']>0
 for s in (0,1):
  trig=(e&(1<<s))>0;ids=np.r_[np.flatnonzero(elig&trig),np.flatnonzero(elig&~trig)];ac=np.flatnonzero(elig&(own==s));vi=np.flatnonzero(elig&(own>=0)&valid&(a['y'].max(1)>0)&(a['y'][:,0]!=a['y'][:,1]));b0=156+173*s;j=18+10*mode
  ex=(Z[ids,b0:b0+173],teach[ids,3+8*s:10+8*s],Z[ac,b0:b0+173],teach[ac,j+2+3*s:j+5+3*s],Z[vi,b0:b0+173],(teach[vi,j+9]==s).astype('f4')[:,None]);
  for aa,bb in zip(h[s],ex):np.testing.assert_array_equal(aa,bb)
  rec.append(dict(schedule=mode,side=s,probe=len(ids),selected=len(ac),unique_positive=len(vi)))
 for k in (1,2,3):
  ii=np.flatnonzero(elig&(co[:,0]==k)&(b<0)&(a['t']-a['dt']<=2000));np.testing.assert_array_equal(cs[k-1][0],Z[ii,502:659]);np.testing.assert_array_equal(cs[k-1][1],np.c_[np.arcsinh(co[ii,1]/100),co[ii,2]].astype('f4'));rec.append(dict(schedule=mode,free_slots=k,counter_rows=len(ii)))
 free,state=r.s['states'](a,b);ok=elig&(free>0)&(b<0)&(a['t']-a['dt']<=2000);ix=state[ok];tab=np.stack([np.bincount(ix,minlength=36),np.bincount(ix,weights=np.arcsinh(co[ok,1]/100),minlength=36),np.bincount(ix,weights=co[ok,2],minlength=36)]);np.testing.assert_array_equal(tab,r.s['table'](a,b));cohort=np.zeros((2,108,6),'f8')
 for s in (0,1):
  g=Z[:,659+s].astype('i4');tt=teach[:,38+mode*12+s*6:44+mode*12+s*6];
  for k in range(6):cohort[s,:,k]=np.bincount(g,weights=tt[:,k]*eligible35,minlength=108)
 np.testing.assert_allclose(cohort,r.s['cohort'](a,x,z,o[:,12*mode+10]),rtol=1e-13,atol=1e-13);rec.append(dict(schedule=mode,state_table_coordinates=108,cohort_coordinates=1296))
(W/'v15_fit_contract_receipt.json').write_text(json.dumps(dict(status='PASS',contracts=rec,fit_called=False,scope='Original history and state/cohort input construction on bounded complete source fixture; original 125s and 35s embargoes, no fitting or replacing archived historical state books.'),indent=2)+'\n');print('V15 original fitting and table contracts passed',rec)
