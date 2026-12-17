import run05 as U,refine05 as F
import numpy as np,pandas as pd,json,sys
D=U.D;m=int(sys.argv[1]);q=U.R.raw(m);g=U.V.gap(q);f,s,r=U.V.read(m,U.R.CF[0],q,g);ix=np.load(D/f'proposal_req_{m}_1.npz')['ix'];z=U.prepare(q,f,s,r,ix);mod=np.load(D/f'model_{m}.npz');p=U.predict(q,z,U.loadtc(m),mod['co']);cal=mod['cal'];gates=json.loads((D/f'gate_{m}.json').read_text());tabs=np.load(D/f'proposal_model_{m}.npz')['tabs'];pg=json.loads((D/f'proposal_gate_{m}.json').read_text());rows=[];attr=[]
for mode,name in enumerate(['direct','selected_cal','actual','dual']):
 row,a,cf,dg=U.replay(q,z,p,gates[str(mode)],cal,mode);rows.extend(dict(policy=name,**v) for v in U.scores(q,z,row,a,cf))
for mode,name in enumerate(['first_passage','actual_cal','dual_cal']):
 ti,gate=pg[str(mode)];row,a,cf,dg,*_=F.simulate(q,z,p,tabs[ti],F.TH[ti],gate,mode);rows.extend(dict(policy=name,**v) for v in U.scores(q,z,row,a,cf));saved=np.load(D/f'proposal_req_{m}_1.npz');req=np.full(len(ix),-999999,'i4');sel=row>=0;req[sel]=z['req'][row[sel],a[sel]];np.testing.assert_array_equal(req,saved[name+'_req']);np.testing.assert_array_equal(a,saved[name+'_action']);
 if name=='dual_cal':
  for i in np.flatnonzero(sel):
   h=row[i];ac=a[i];j=z['ord'][h];ff=z['f'][i];rr=req[i];rt=q['t'][rr] if rr>=0 else q['t'][ff]-rr-1;ref_rt=min(q['t'][ff]+26500,q['t'][ff+z['r'][i]]) if z['r'][i]>0 else q['t'][ff]+26500;rowd=dict(month=m,ix=int(ix[i]),side=int(z['s'][i]),role=int(z['gr'][h]%2),action=int(ac),decision_age=int(q['t'][j]-q['t'][ff]),request_age=int(rt-q['t'][ff]),baseline_request_age=int(ref_rt-q['t'][ff]),confidence=float(cf[i]),all_known=int(z['k'][h,ac].all() and z['bk'][i].all()));
   for li,l in enumerate(U.LAT):
    k=bool(z['k'][h,ac,li] and z['bk'][i,li]);rowd[f'delta_{l}']=int(z['val'][h,ac,li]-z['bv'][i,li]) if k else np.nan
   attr.append(rowd)
pd.DataFrame(rows).assign(month=m).to_csv(D/f'matched_{m}.csv',index=False);pd.DataFrame(attr,columns=['month','ix','side','role','action','decision_age','request_age','baseline_request_age','confidence','all_known','delta_0','delta_250','delta_1000']).to_csv(D/f'attribution_{m}.csv',index=False);print('MATCHED',m,len(ix),flush=True)
