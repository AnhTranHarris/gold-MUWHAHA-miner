"""Recover original frozen July R99/R61 advisers, no model fitting."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import argparse, ctypes as C, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
W=Path(__file__).resolve().parents[1]
QSHA='2dead821ea2cca9089715c36bc6b06e8fe4fa3eefd7f13b1a0535ae5f5574bc8'
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):
 with np.load(p,allow_pickle=False) as z:return dict(z)
def main(root,tape,output):
 p=root/'route_connection';sys.path.insert(0,str(p));from route_inference import infer
 assert digest(tape)==QSHA
 q=np.memmap(tape,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')
 a=load(p/'source/full_union_source16.npz');b=load(p/'source/full_union_source12.npz');f=a['f'];n=len(f)
 assert hashlib.sha256(a['x'].tobytes()).hexdigest()=='3117ac3def2b9c354f2cb7f83eb81e570328bff1ac0e551ea41e452c92755db5';assert hashlib.sha256(f.tobytes()).hexdigest()=='bf36e8c312ba6e3f0c891dc6e7553f1af7c27b12e471afbe030ec944277ca36b'
 u=load(W/'v16_archive_union_all_months.npz');np.testing.assert_array_equal(f,u['f7']);np.testing.assert_array_equal(a['mask'],u['mask7']);np.testing.assert_array_equal(a['p'],u['p7']);del u
 dt=np.ascontiguousarray(q['t'][f-1]);t=np.ascontiguousarray(q['t'][f]);assert np.all(np.diff(f)>0)
 witness=load(root/'july/loss_models/heldout_advice.npz');cut=int(witness['train_cutoff_ms']);eligible=dt>cut
 paths=[p/'models'/x for x in ('original/policy_heads_1_7.npz','original/r61/heads_1_7.npz','loss/policy_heads_1_7.npz','loss/r61_loss_heads.npz')]
 assert digest(paths[0])==digest(W/'original_v16/policy_heads_1_7.npz');assert digest(paths[1])==digest(W/'original_v12/heads_1_7.npz')
 for j in (2,3):assert digest(paths[j])==digest(root/'july/loss_models'/paths[j].name)
 val,valid=infer(a,b,*map(load,paths),eligible)
 def advice(book):
  v=val[:,book];raw=v[:,:,3:31].reshape(n,2,7,4);direct=raw[:,:,:,0]+4*(raw[:,:,:,1]-.805011*raw[:,:,:,2])-.15*raw[:,:,:,3]
  o=np.full((n,7,9),np.nan,'f4');o[:,:,0]=np.tanh(direct[:,1]-direct[:,0]);o[:,:,1]=(.65*(np.clip(v[:,1,1],0,1)-np.clip(v[:,0,1],0,1))+.35*np.tanh(v[:,1,0]-v[:,0,0]))[:,None]
  vv=val[:,1,:,2] if book==0 else v[:,:,2];o[:,:,2]=(vv[:,1]-vv[:,0])[:,None];parent=a['p'][:,1];o[:,:,3]=np.where(parent<0,0,2*parent-1)[:,None];o[:,:,4]=np.tanh(v[:,1,31:38]-v[:,0,31:38]);o[b['available'],:,5:]=v[b['available'],0,None,52:56]
  if book==2:o[~eligible]=np.nan
  return o
 dual=advice(0);loss=advice(2);idx=np.searchsorted(f,witness['f']);np.testing.assert_array_equal(f[idx],witness['f']);assert eligible[idx].all() and b['available'][idx].all();np.testing.assert_array_equal(b['g'][idx],witness['group']);err=float(np.max(abs(loss[idx]-witness['advice'])));print('archived advice max error',err,flush=True);np.testing.assert_allclose(loss[idx],witness['advice'],rtol=1e-4,atol=2e-5)
 route=load(W/'r99_route_month7.npz');np.testing.assert_array_equal(route['f'],f);np.testing.assert_array_equal(route['p'],a['p'][:,1]);assert bool(route['fallback']);decision=route['out'];ref=load(W/'original_v16/policy_decisions_1_7.npz');np.testing.assert_array_equal(decision,np.where(np.unpackbits(ref['R99_unified_chosen'])[:n],np.unpackbits(ref['R99_unified_sell'])[:n],-1).astype('i1'))
 output.mkdir(parents=True,exist_ok=True);so=output/'reservation.so';subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(W/'inherited_dual_entry/reservation.cpp'),'-o',str(so)],check=True)
 st=np.empty(n,'i1');r=C.CDLL(str(so));r.inherited_states.argtypes=[C.c_int]+[C.c_void_p]*4;r.inherited_states.restype=C.c_int;assert r.inherited_states(n,*[C.c_void_p(x.ctypes.data) for x in (dt,t,np.ascontiguousarray(decision),st)])==1
 g=np.where(b['available'],b['g'],-1).astype('i1');legacy=np.tile(np.array([0,1],'i1'),(n,1));cal=load(W/'original_v12/cal_1_7.npz')['R61_competing'];ix=np.flatnonzero(b['available']);sc=dual[ix,0,5:]
 for side in (0,1):
  j=cal[g[ix],side,0].astype('i4');th=cal[g[ix],side,1];legacy[ix[sc[np.arange(len(ix)),j]*(1-2*side)>th],side]=1-side
 base=dict(month=7,full_offer_count=n,quote_sha256=QSHA,source16_sha256=digest(p/'source/full_union_source16.npz'),source12_sha256=digest(p/'source/full_union_source12.npz'),r99_route_exact=True,r61_source_matches=int(b['available'].sum()),fitted_new_models=False,current_month_outcomes_used=False)
 dest=output/'m07_dual_entry.npz';np.savez_compressed(dest,f=f,advice=dual,original_state=st,group=g,legacy=legacy,decision=decision,score=np.ascontiguousarray(val[:,0,:,31:38].transpose(0,2,1)),threshold=route['threshold'],parent=a['p'][:,1],mask=a['mask']);dest.with_suffix('.json').write_text(json.dumps(base|dict(data_sha256=digest(dest),native_heads_sha256=digest(paths[0]),v12_heads_sha256=digest(paths[1]),loss_heads_inherited=False,r61_full_population_route_verified=False),indent=2)+'\n')
 dest=output/'m07_loss_entry.npz';np.savez_compressed(dest,f=f,decision_ms=dt,advice=loss,original_state=st,group=g,legacy=np.tile(np.array([0,1],'i1'),(n,1)),available=eligible.astype('u1'),trained_before_ms=np.full(n,cut,'i8'));receipt=base|dict(data_sha256=digest(dest),objective='maximum-loss-severity',population='complete-original-offer-universe',availability='prior-only-no-outcome-selection',independent_loss_bank=True,loss_model_sha256=digest(paths[2]),loss_r61_model_sha256=digest(paths[3]),loss_legacy_calibrated=False,prior_cutoff_ms=cut,eligible_r99=int(eligible.sum()),eligible_r61=int((eligible&b['available']).sum()),archived_heldout_rows=len(idx),archived_adviser_coordinates=int(witness['advice'].size),archived_advice_max_abs_error=err,archived_state_match=int((st[idx]==witness['state']).sum()),no_new_fit=True);dest.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('tape',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.source,a.tape,a.output)
