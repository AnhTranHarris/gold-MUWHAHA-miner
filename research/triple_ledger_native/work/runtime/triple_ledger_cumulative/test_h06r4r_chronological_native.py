"""Original quote tape, time-selected original offer windows, all 4R phases.
Restricted offer diagnostic: not a full native-month population, no fitting.
Uses original protected lifecycle and actual native book settlement, not source
hypothetical rows relabelled as native. Preserve original absolute ordinals.
"""
from pathlib import Path
import os,sys
W=Path(__file__).resolve().parent
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
p=W/'test_trail_native.py';src=p.read_text();src=src[:src.index('results=[]\nfor month')]
src=src.replace("str(W/'engine_aovl.so')","str(W/'engine_aovl_pretraining_lifecycle.so')").replace("str(W.parent/'TL_PLERCI_CANDIDATE/engine_aovl_source_state_research.so')","str(W/'engine_aovl_pretraining_teacher.so')")
src=src.replace("assert B(lib,'hg_hft_lifecycle_enable',[P])(h);assert B(lib,'hg_plerci_enable',[P])(h)","pass")
exec(compile(src,str(p),'exec'))
from h06r4r_pretraining import EconomicSource,MODES
from h06r4q_pretraining import RaceSource,CONFIGS
from h06r4r_complete_calibration import CompleteDispatch,original_requests,_ORIGINAL,LAT,ROLES
from lifecycle_ordinary_consumers import activate,NativeLifecycleBookInputs
from h06r4p_pretraining import connect_h06r4p_native
from h06r4q_pretraining import connect_h06r4q_native
from h06r4r_pretraining import connect_h06r4r_native
import v12_full_month_inputs_archive_parity as prep
month=2;capital=500;lev=500
raw=W.parent/'tl_range05_scratch/raw';q=np.memmap(raw/'month02.bin',QT,'r');n=len(q)
reference=EconomicSource(RaceSource(raw/'month02.bin',2));sample,_=reference.sample(CONFIGS[0]);days=np.unique(sample['t']//86400000);a=int(days[int(.35*len(days))]*86400000);b=int(days[int(.65*len(days))]*86400000);del sample
# Select fixed first 400 original offers during the first open session in each
# phase (and leave 32 s maturity margin). No outcome-dependent selection.
original_schedule=prep.schedule
selection={}
def selected_schedule(m,q,source,router):
 f,s,c,entry=original_schedule(m,q,source,router);ff=f[::2];t=q['t'][ff];valid=np.zeros(len(ff),bool)
 for start,stop,flat,close in window:
  valid|=(t>=start)&(t<stop-32000)
 keep=[]
 for lo,hi in ((int(q['t'][0]),a),(a,b),(b,int(q['t'][-1]))):
  ix=np.flatnonzero(valid&(t>=lo)&(t+32000<hi))[:400];assert len(ix)==400;keep.extend(ix.tolist())
 ix=np.array(keep,'i4');ii=np.column_stack([ix*2,ix*2+1]).ravel();selection.update(offer_indices=ix.tolist(),fills=ff[ix].tolist(),phase_counts=[400]*3)
 return np.ascontiguousarray(f[ii]),np.ascontiguousarray(s[ii]),np.ascontiguousarray(c[ix]),np.ascontiguousarray(entry[ii])
prep.schedule=selected_schedule
z,e,entry,protection,release=prep.prepare(month,q,W.parent/'tl_gram_scratch',W.parent/'tl_4r_phase_fixture_cache',W.parent/'V5R03_PROTECTED');f=z['f'];s=z['s'];print('phase inputs ready',len(f),a,b,flush=True)
handles=[]
try:
 h,k=config(new,month,capital,lev,q,f,z,e,entry,1,None);handles.append((new,h));obs=run(new,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);assert len(shadow)>0
 B(new,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((old,h));baseline=run(old,h,k,n);B(old,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((new,h));activate(new,h);candidate=run(new,h,k,n);exact_run(baseline,candidate)
 st,o,d,*_=candidate;print('restricted native phase execution',int(d[1]),int(o[:,5].sum()),flush=True);assert sum(o[:,5])==round(st[0]-capital*100)
 book=NativeLifecycleBookInputs(new,h,f,s)
 source,trace,_=connect_h06r4p_native(new,h,book,raw/'month02.bin',month,n-1)
 race_source,race,_=connect_h06r4q_native(new,h,book,raw/'month02.bin',month,n-1,o,source)
 source4r,receiver,_=connect_h06r4r_native(race_source,race);dispatch=CompleteDispatch(receiver);next_source=EconomicSource(RaceSource(raw/'month03.bin',3));fold=dispatch.fold(next_source);assert not fold.complete_frontier
 solver=np.linalg.solve
 def deny(*a,**k):raise AssertionError('solver invoked during pretraining')
 np.linalg.solve=deny
 totals=np.zeros(3,'i8');contracts=[];checks=0;locks=0;native_lanes=set()
 try:
  for key in receiver.histories:
   for peer in (False,True):
    for trace_only in (False,True):
     c=fold.calibration_contract(key,peer,trace_only)
     if c is None:continue
     data,hm,em,cm,score=c;counts=[int(hm.sum()),int(em.sum()),int(cm.sum())];totals+=counts;native_lanes.add(key);contracts.append(dict(lane=key,peer=peer,trace_only=trace_only,phase_paths=counts))
     ap,sp=source4r.forecasts(data)
     for mode in (MODES[-1],) if trace_only else MODES[:-1]:
      p=_ORIGINAL['policy'](data,mode,ap,sp,source4r.bank.get(mode,{}));requests=original_requests(data,p,source4r.gates,mode)
      # Use original frozen reference requests, never calibrate new thresholds.
      for request in requests.values():
       for mask in (hm,em,cm):
        for lat in LAT:
         r=score.score(score.q,score.gap,data,request,mask,lat);assert r['n']==int(mask.sum());checks+=1
    try:fold.fit(key,peer)
    except PermissionError:locks+=1
    else:raise AssertionError('training not locked')
 finally:np.linalg.solve=solver
 assert (totals>0).all(),totals
 report=dict(status='PASS_RESTRICTED_NATIVE_CHRONOLOGICAL_PHASES',month=month,quotes=n,restricted_offers=True,selection=selection,phase_boundaries=[a,b],native_paths=len(receiver.cache),native_lanes=len(native_lanes),closed=int(d[1]),net_cents=int(o[:,5].sum()),phase_lane_paths=totals.tolist(),contracts=contracts,original_score_calls=checks,training_lock_rejections=locks,full_population_verified=False,complete_frontier=False,execution_parity=True,fit_called=False,authority_changed=False)
 (W/'h06r4r_chronological_native_receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('selection','contracts')}),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
