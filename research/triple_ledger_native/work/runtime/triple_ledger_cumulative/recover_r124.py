"""Restore historical R124 thresholds from original frozen forecasts, no fitting.
Requires source-exact complete prior month quotes, source population and original stage scan.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
import ctypes as C, hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from v19_source import OriginalV19
from v9_source import load
ROOT=Path(__file__).resolve().parent; SRC=ROOT/'original_v19'; T=Path(sys.argv[1]); RAW=Path(sys.argv[2]); months=tuple(map(int,sys.argv[3:]))
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);S=np.dtype([('d','i4'),('f','i4'),('valid','i4'),('b','i4'),('s','i4'),('delta1','i4'),('delta5','i4'),('eligible','i4'),('x','f4',(72,))]);Q=np.dtype([('t','i8'),('b','i4'),('a','i4')]);
sha=lambda f:hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
pins={Path(p).name:h for h,p in (x.split() for x in (SRC/'RAW_QUOTES.sha256').read_text().splitlines())};rpins={Path(p).name:h for h,p in (x.split() for x in (SRC/'RECOVERED.sha256').read_text().splitlines())};
# Recovery invokes the untouched original source adapter from the predecessor.
# Do not rely on the output table as an input to its own regeneration.
class RecoveryV19(OriginalV19):
 def load_recovered_delay(self): pass
original=RecoveryV19();decode=load(SRC/'pack_decisions.py',{'decode'})['decode'];router=C.CDLL(str(ROOT/'v19_router.so'));router.route.argtypes=[C.c_int]+[C.c_void_p]*7;router.route.restype=None
route=load(SRC/'research.py',{'route','offers1'},dict(lib=router));union=np.load(ROOT/'v16_archive_union_all_months.npz');source={}
def read_month(m):
 qf=RAW/f'month{m:02}.bin';rf=T/f'm{m}.rows';assert sha(qf)==pins[qf.name];assert sha(rf)==rpins[rf.name];q=np.memmap(qf,Q,'r');r=np.memmap(rf,D,'r');z=[np.memmap(T/f'm{m}.{k}',S,'r') for k in range(3)];assert all(len(a)==len(r) for a in z)
 f=union[f'f{m}'];p=np.full((len(r),2),-1,'i1');i=np.searchsorted(r['f'],f);np.testing.assert_array_equal(r['f'][i],f);p[i]=union[f'p{m}'];d=np.ascontiguousarray(np.stack([a['d'] for a in z]));el=np.ascontiguousarray(np.stack([a['eligible'] for a in z]),dtype='u1');arc=decode(np.load(SRC/f'packed{m}.npz'));np.testing.assert_array_equal(arc['f'],r['f']);np.testing.assert_array_equal(arc['d'],d)
 a=(r,p,z,q,d,el);pri=np.ones((3,len(r)),'f4');
 for mode in (0,1):
  o,st=route['route'](a,route['offers1'](p[:,mode],p[:,mode],0),pri);np.testing.assert_array_equal(o,p[:,mode]);i=np.flatnonzero(o>=0);tag=f'{mode}_parent';np.testing.assert_array_equal(i,arc[tag+'_i']);np.testing.assert_array_equal(o[i],arc[tag+'_s']);np.testing.assert_array_equal(st[i],arc[tag+'_k'])
 scores=[]
 for k in range(3):
  h=original.h[m,k];heads=[tuple(h[f'{name}{s}'] for name in ('W','Ac','Vi','Co','pairs')) for s in (0,1)];scores.append(original.r['predict'](r,z[k],(h['mu'],h['sd'],heads)))
 print('authenticated original source and frozen predictions',m,len(r),len(q),flush=True)
 return a,arc,scores
out=[]
for m in sorted(set(months)|{m-1 for m in months}):source[m]=read_month(m)
for m in months:
 prev,_,ps=source[m-1];a,arc,sc=source[m];r,p,z,q,d,el=a;pr,pp,pz,*_=prev;pri=np.ones((3,len(r)),'f4');checks=[];delays=[]
 for mode in (0,1):
  # Corroborate prior forecast geometry using independently archived stage-zero thresholds.
  for col,name in enumerate(['R121_proxy','R122_innovation','R123_contrastive','R123_dualbook']):
   th=np.asarray(original.r['corr_cal'](pz[0],pp[:,mode],ps[0],col));want=original.cal[m,mode].loc[name].to_numpy();np.testing.assert_allclose(th,want,rtol=1e-5,atol=2e-6);checks.append({'mode':mode,'model':name,'threshold':[None if np.isinf(x) else float(x) for x in th]})
  for k in (1,2):
   th=original.calibrate_delay(m,mode,k,pz[k],pp[:,mode],ps[k]);par=p[:,mode];c=original.r['correct'](par,sc[k],0,th);o,st=route['route'](a,route['offers1'](par,c,k),pri);tag=f'{mode}_R124_delay{k}_correct';i=np.flatnonzero(o>=0);np.testing.assert_array_equal(i,arc[tag+'_i']);np.testing.assert_array_equal(o[i],arc[tag+'_s']);np.testing.assert_array_equal(st[i],arc[tag+'_k']);delays.append(dict(mode=mode,stage=k,threshold=[None if np.isinf(x) else float(x) for x in th],archived_decisions=len(i),changed=int((o[i]!=par[i]).sum())))
 rec=dict(month=m,prior_month=m-1,prior_source_rows=len(pr),prior_quotes=len(prev[3]),current_source_rows=len(r),current_quotes=len(q),stage_zero_checks=len(checks),delays=delays);out.append(rec);print(rec,flush=True)
# JSON null is the original infinite no-correction threshold, not missing state.
receipt=dict(status='PASS_ORIGINAL_ARCHIVED_DECISION_PARITY',fit_called=False,months=out,scope='Restored original historical R124 deterministic calibration from original frozen heads and complete authenticated prior population; not new fitting or authority.')
(ROOT/'r124_recovered_calibration.json').write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n')
