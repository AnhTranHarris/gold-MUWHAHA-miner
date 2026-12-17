import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import json,hashlib,gc
from dataclasses import replace
from pathlib import Path
import numpy as np
from v12_source_population_windows import ArchivePopulation
from v12_native_chronological import NativeHistory
from v12_chronological_connection import ChronologicalConnection,PriorForecast
from r66_r68_connection import digest
W=Path(__file__).resolve().parent;T=W.parent/'tl_v12_complete_work';S=W.parent/'tl_r66_scratch';Q=W.parent/'tl_range05_scratch/raw'
a=ArchivePopulation(S,Q,T,W.parent/'AOVL30_v11_trajectory_opportunity_research.zip');n=NativeHistory([W/f'v12_native_month{m}_chronology.npz' for m in (2,3)]);c=ChronologicalConnection(a,n)
rows=0;original_checks=0;native_reference_checks=0;jobs=[];hashes={};reject=0;lanes=[]
for m in range(1,10):
 z=a.load_month(m);rows+=len(z.f)
 for i in range(0,len(z.f),20000):
  ids=np.arange(i,min(i+20000,len(z.f)));cash,labels=c.reference_dual(m,ids);v=z.valid[ids]>0;original_checks+=int(v.sum())*14
  assert np.all(cash[v,1]<=cash[v,0]);assert np.all(labels[v,1,:,0:2]>=0)
 for kind in ('native','event'):
  p=T/f'dual{m}.{kind}';hashes[p.name]=digest(p)
 if m in n.months:
  meta,d=n.months[m];lookup={int(f):i for i,f in enumerate(z.f)};ids=np.array([lookup[int(f)+1] for f in d['src_id']]);v=d['src_valid'];np.testing.assert_array_equal(z.g[ids],d['src_group']);np.testing.assert_array_equal(z.dt[ids],d['src_dt']);np.testing.assert_array_equal(z.t[ids],d['src_fill_ms']);np.testing.assert_array_equal(z.valid[ids]>0,v)
  cash,labels=c.reference_dual(m,ids[v]);np.testing.assert_array_equal(cash,d['src_cash'][v]);np.testing.assert_array_equal(labels,d['src_labels'][v]);native_reference_checks+=int(v.sum())*28
  for side in (0,1):np.testing.assert_allclose(a.basis(m,ids,side),d['src_basis'][:,side],atol=2e-6,rtol=2e-5);native_reference_checks+=len(ids)*161
 if m<2:continue
 dt=int(z.dt.min())
 for mode in (0,1):
  for b in (1,2):
   for s in (0,1):
    p=c.source_jobs(m,dt,mode,b,s)
    if b==1:
     ref=a.original_fit_inputs(m,dt,mode,s)
     assert set(p)==set(ref)
     for k,v in p.items():
      np.testing.assert_array_equal(v.arguments['z'],ref[k].arguments['z']);np.testing.assert_array_equal(v.arguments['Y'],ref[k].arguments['Y']);assert v.arguments['reg']==ref[k].arguments['reg']
     del ref
    jobs.append(dict(month=m,mode=mode,teacher=b,side=s,jobs={k:len(v.arguments['z']) for k,v in p.items()}));del p;gc.collect()
  if m==4:
   for b in range(3):
    for s in range(2):
     try:c.prepare(m,dt,mode,(b,s),False);raise AssertionError('prefix admitted as sealed')
     except ValueError:reject+=1
     plan=c.prepare(m,dt,mode,(b,s),True);assert plan['own'] and len(plan['incoming'])==4 and all(plan['incoming'].values());assert plan['source_reference'] and set(plan['calibration'])=={1,2} and all(plan['calibration'].values());assert not plan['fit_called']
     for t,cal in plan['calibration'].items():
      assert cal['months']==[2,3] and cal['previous']['month']==3 and cal['recipient']==(b,s)
      for h in cal['history']:
       assert h['ready'].max()<dt and np.all(h['decision_ms']<h['ready'])
       if t==2:assert np.all(h['Y'].min(1)<=0) # signed destructive economic record, not positive severity
     lanes.append(dict(mode=mode,book=b,side=s,own=list(plan['own']),incoming={str(k):list(v) for k,v in plan['incoming'].items()},source={str(k):[v.teacher,v.side,v.month,v.mode] for k,v in plan['source_reference'].items()},history={str(k):v['months'] for k,v in plan['calibration'].items()}))
   # Real March query with authentic February frozen source forecasts, diagnostic only.
   meta,d=n.months[3]
   for b in range(3):
    for s in range(2):
     for t in (1,2):
      cal=n.calibration_inputs(3,int(d['src_dt'].min()),mode,t,None if b==t else (b,s),True)
      if not cal:continue
      ii=np.flatnonzero((d['src_parent'][:,5 if mode==0 else 8]>=0)&(d['src_policy'][:,14*mode+1:14*mode+11]>=0).all(1))
      i=int(ii[0]);q=dict(month=3,parent=d['src_parent'][i],out=d['src_policy'][i],x=d['src_frame'][i],dt=int(d['src_dt'][i]),g=int(d['src_group'][i]));bindings=n.bind_source_diagnostic(cal,q);assert 'hierarchy' in bindings and 'peer' in bindings
      h=cal['previous'];s0=int(h['S'][0]);j=h['S']==s0
      p=PriorForecast(2,t,s0,h['recipient'],mode,h['ids'][j],h['decision_ms'][j],int(h['decision_ms'].min())-1,'0'*64,h['SC'][j],h['PE'][j],np.where(h['FL'][j],1-s0,s0),np.zeros(j.sum(),'f4'),'inherited_source_diagnostic')
      try:c.bind_book_forecasts(h,p,{});raise AssertionError('frozen reference impersonation')
      except ValueError:reject+=1
      try:c.bind_book_forecasts(h,replace(p,domain='book_out_of_fit'),{});raise AssertionError('unregistered OOF admitted')
      except ValueError:reject+=1
 print('complete source month',m,'rows',rows,'native witness coordinates',native_reference_checks,'fit bindings',sum(len(j['jobs']) for j in jobs),flush=True)
assert rows==2472750 and len(lanes)==12
receipt=dict(status='PASS_SOURCE_POPULATION_AND_NATIVE_CHRONOLOGICAL_CONNECTION',original_source_rows=rows,original_reference_coordinate_checks=original_checks,native_reference_coordinates=native_reference_checks,source_fit_argument_bindings=sum(len(j['jobs']) for j in jobs),source_jobs=jobs,recipient_schedule_plans=lanes,invalid_history_rejections=reject,source_dual_hashes=hashes,fit_called=False,authority_changed=False,native_months=[n.months[m][0] for m in n.months],scope='All nine original source populations; two authentic ordinary protected native prefixes; book-specific OOF future input contract, not trained weights. Full native month replays and authorized training remain separate.')
(W/'v12_chronological_connection_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS',rows,original_checks,native_reference_checks,len(lanes),reject,flush=True)
