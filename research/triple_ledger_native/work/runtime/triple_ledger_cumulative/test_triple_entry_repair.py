"""Focused native wiring regression on the protected January quote tape.
Test-only adviser fixtures exercise every original mechanism entry interface;
this is NOT fitted performance evidence or an economic policy qualification.
"""
from pathlib import Path
import ctypes as C, json, os, hashlib, sys
import numpy as np
from inherited_dual_entry.triple_handoff import enable_peers, read_entry, collect, LossHandoff
W=Path(__file__).resolve().parent
P=C.c_void_p;I=C.c_int;L=C.c_int64;F=C.c_double
ptr=lambda x:x.ctypes.data
def bind(lib,name,args,ret=I):f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);q=np.fromfile(W/'quotes.bin',QT);n=len(q)
offers=np.fromfile(W/'offers1.bin',dtype=[('decision','<i4'),('fill','<i4'),('parent','i1'),('scores','<f4',(7,2))]);a=offers[(offers['fill']<n)&(offers['parent']>=0)];f0=np.ascontiguousarray(a['fill'],'i4');s0=np.ascontiguousarray(a['parent'],'i1');assert np.all(f0==a['decision']+1)
f=np.repeat(f0,2);s=np.tile(np.array([0,1],'i1'),len(f0));N=len(f0)
off=np.zeros(len(f)+1,'i4');scores=np.ascontiguousarray(a['scores'].reshape(-1,14),'f4');th=np.zeros(2,'f8');empty=np.zeros(1,'i4');ch=np.zeros(4,'i1');z9=np.zeros(13,'f4');mask=np.zeros(13,'u1');ef=np.zeros(65,'f4')
# Deliberately independent deterministic fixture arrays, never used in the ordinary driver.
rng=np.random.default_rng(412);profit=rng.uniform(-.9,.9,(N,7,9)).astype('f4');loss=rng.uniform(-.9,.9,(N,7,9)).astype('f4');state=np.arange(N,dtype='i8')%7;state=state.astype('i1');group=(np.arange(N)%4).astype('i1');legacy=np.tile(np.array([0,1],'i1'),(N,1));valid=np.ones(N,'u1');valid[::4]=0;fit=np.full(N,q['t'][0]-1,'i8');fit[1::11]=q['t'][f0[1::11]-1] # must NOT publish at equal frontier
available=(valid==1)&(fit<q['t'][f0-1]);assert available.any() and not available.all()
ABI=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I]

def run(name,mode,peers=False,bank=False):
 lib=C.CDLL(str(W/name));B=lambda name,args,ret=I:bind(lib,name,args,ret)
 st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8');out=np.zeros((len(f),17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8')
 B('configure_leverage',[F],None)(500.);h=B('hg_event_begin',ABI,P)(ptr(q),n,n,ptr(f),ptr(s),len(f),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),0,0,1,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,0.,0.,0,1,int(f0[0]));assert h
 try:
  assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h)
  assert B('sp43_init',[P,I]+[P]*4)(h,mode,*map(ptr,(profit,state,group,legacy)))
  if peers:enable_peers(lib,h)
  if bank:
   assert B('ml_specialist_init_masked',[P,I]+[P]*6)(h,mode,*map(ptr,(loss,state,group,legacy,valid,fit)))
  assert B('hg_event_advance',[P,I])(h,n);assert B('hg_event_finish',[P])(h);assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag))
  nb=B('dl41_count',[P])(h);book=np.empty((nb,23),'i8');lb=np.empty_like(book);assert B('dl41_read',[P,P,I])(h,ptr(book),nb);assert B('ml_read',[P,P,I])(h,ptr(lb),nb)
  trace=np.empty((N,12),'f8');top=np.empty((N,84),'f4');assert B('sp43_read',[P,P,P,I])(h,ptr(trace),ptr(top),N)
  pack=collect(lib,h,f0) if peers else None
  if peers:
   assert np.all(pack['available'][:,0]);assert np.all(pack['available'][:,2]);assert np.array_equal(pack['trace'][:,0],trace)
   assert np.array_equal(pack['meta'][:,0,4],pack['meta'][:,2,4]);np.testing.assert_array_equal(pack['advice'][:,0],pack['advice'][:,2]);
   assert np.array_equal(pack['available'][:,1],available if bank else np.zeros(N,'u1'));assert np.array_equal(pack['available'][:,3],pack['available'][:,1])
   if bank:
    lt=np.empty((N,12),'f8');assert B('ml_specialist_read',[P,P,I])(h,ptr(lt),N);np.testing.assert_array_equal(pack['trace'][available,1],lt[available]);np.testing.assert_array_equal(pack['meta'][available,0,4],pack['meta'][available,1,4]);np.testing.assert_array_equal(pack['meta'][available,0,4],pack['meta'][available,3,4]);np.testing.assert_array_equal(pack['advice'][available,1],loss[np.flatnonzero(available),np.where(state[available]<0,6,state[available])]);np.testing.assert_array_equal(pack['advice'][available,1],pack['advice'][available,3]);assert np.any(pack['trace'][available,1,7]!=pack['trace'][available,3,7])
   for k in range(N):
    for r in range(3):
     for side in range(2):
      for source in range(2):
       i=(2 if source==0 else 1) if r==2 else (0 if source==0 else 3)
       x=read_entry(lib,h,k,r,side,source,int(f0[k])-1);assert bool(x is not None)==bool(pack['available'][k,i]);assert read_entry(lib,h,k,r,side,source,int(f0[k])-2) is None
       if x is not None:
        for value,expected in zip(x,(pack['meta'][k,i],pack['advice'][k,i],pack['trace'][k,i])):np.testing.assert_array_equal(value,expected)
  return (st,out,diag,book,lb,trace,top),pack
 finally:B('hg_event_free',[P],None)(h)

if __name__=='__main__':
 result=[]
 for mode in range(17):
  base,_=run('engine_aovl_r08_native.so',mode)
  peer,none=run('engine_aovl_triple_entry_native.so',mode,True,False)
  cand,pack=run('engine_aovl_triple_entry_native.so',mode,True,True)
  for x,y,z in zip(base,peer,cand):np.testing.assert_array_equal(x,y);np.testing.assert_array_equal(x,z)
  result.append(dict(mode=mode,quotes=n,offers=N,bank_available=int(available.sum()),four_native_lanes=pack['available'].sum(0).tolist(),no_bank_lanes=none['available'].sum(0).tolist(),actual_closed=int(cand[2][1]),actual_and_both_virtual_books_exact=True,original_trace_and_topology_exact=True,peer_target_domain_distinct=True,six_recipient_addresses_verified=True,premature_and_unavailable_rejected=True))
  print(json.dumps(result[-1]),flush=True)
 Path(sys.argv[1]).write_text(json.dumps(dict(scope='real protected January quotes; deterministic test-only independent adviser fixtures, no model fit or policy qualification',results=result),indent=2)+'\n')
