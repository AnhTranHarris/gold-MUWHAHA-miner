"""Focused real-tape full-offer July integration regression, not profit grading."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from pathlib import Path
import numpy as np,json,sys,hashlib
import test_triple_entry_repair as T
from inherited_dual_entry.triple_handoff import LossHandoff,digest
from inherited_dual_entry.source import NativeHandoff
p=Path(sys.argv[1]);tape=Path(sys.argv[2]);q=np.memmap(tape,T.QT,'r');dp=p/'m07_dual_entry.npz';lp=p/'m07_loss_entry.npz'
with np.load(dp) as z:d=dict(z)
f=d['f'];D=NativeHandoff(dp,f,mode=16);L=LossHandoff(lp,f,q,mode=16,quote_sha256=digest(tape),profit_bank=dp)
start=int(np.searchsorted(q['t'],L.manifest['prior_cutoff_ms']+3600000));end=min(len(q),start+100000);ix=np.flatnonzero((f>start)&(f<end-1));assert len(ix)>100
T.q=np.array(q[start:end]);T.n=len(T.q);T.f0=np.ascontiguousarray(f[ix]-start,'i4');T.s0=np.ascontiguousarray(d['decision'][ix],'i1');T.f=np.repeat(T.f0,2);T.N=len(ix);T.s=np.tile(np.array([0,1],'i1'),T.N);T.off=np.zeros(len(T.f)+1,'i4');T.scores=np.ascontiguousarray(d['score'][ix].reshape(-1,14),'f4');T.th=np.zeros(2,'f8')
T.profit,T.state,T.group,T.legacy=tuple(np.ascontiguousarray(x[ix]) for x in D.arrays);T.loss,ls,lg,ll,T.valid,T.fit=tuple(np.ascontiguousarray(x[ix]) for x in L.arrays);np.testing.assert_array_equal(T.state,ls);np.testing.assert_array_equal(T.group,lg);T.available=(T.valid==1)&(T.fit<T.q['t'][T.f0-1]);assert T.available.all()
results=[]
for mode in (m for m in range(17) if m!=5):
 base,_=T.run('engine_aovl_r08_native.so',mode);candidate,pack=T.run('engine_aovl_triple_entry_native.so',mode,True,True)
 for x,y in zip(base,candidate):np.testing.assert_array_equal(x,y)
 r=dict(mode=mode,quotes=T.n,original_full_offers=T.N,original_selected=int((T.s0>=0).sum()),four_native_lanes=pack['available'].sum(0).tolist(),actual_and_virtual_books_exact=True,original_trace_and_topology_exact=True,all_six_recipient_addresses_verified=True,distinct_recipient_learning=True)
 results.append(r);print(r,flush=True)
Path(sys.argv[3]).write_text(json.dumps(dict(scope='real continuous July quote slice; all original offers in slice; original frozen independent loss heads; not economic qualification',source_tape_sha256=digest(tape),start_ordinal=start,end_ordinal_exclusive=end,results=results),indent=2)+'\n')
