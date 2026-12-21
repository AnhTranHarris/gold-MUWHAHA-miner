"""Boundary tests of fused V1 payload and scalar regret against original."""
import ctypes as C
import subprocess,sys,tempfile
from pathlib import Path
import numpy as np,pandas as pd
D=Path(__file__).resolve().parent
runtime=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(runtime/'original_v1'))
import aovl30 as v1
P=C.c_void_p;I=C.c_int;L=C.c_int64
code=r'''
#include "maturity_packet.hpp"
struct Q{int64_t t;int32_t b,a;};
extern "C" int path(const Q*q,int n,int f,double*out,int64_t*m){
 auto p=tl_chrono::scan(q,n,f,nullptr,true,true);
 std::copy(p.v1.begin(),p.v1.end(),out);std::copy(p.v1meta.begin(),p.v1meta.end(),m);return 1;
}
extern "C" int grade(int s,int64_t c,int64_t ms,int64_t es,int64_t e,double*z,int64_t*m,double*out){
 return tl_chrono::v1_grade(s,c,ms,es,e,z,m,out);
}
'''
rng=np.random.default_rng(20261220)
fields=['best_trade_cents','best_action_cents','same_side_peak_cents','opposite_side_peak_cents','direction_regret_cents','reference_exit_comparable','exit_regret_cents','total_trade_regret_cents','wait_inclusive_regret_cents','direction_correct_exclusive','strict_continuity']
with tempfile.TemporaryDirectory() as t:
 cpp=Path(t)/'test.cpp';so=Path(t)/'test.so';cpp.write_text(code)
 subprocess.run(['g++','-O3','-std=c++17','-ffp-contract=off','-shared','-fPIC','-I'+str(D.parent/'chronological_delivery'),str(cpp),'-o',str(so)],check=True)
 a=C.CDLL(str(so));a.path.argtypes=[P,I,I,P,P];a.path.restype=I;a.grade.argtypes=[I,L,L,L,L,P,P,P];a.grade.restype=I
 pts=0;grades=0
 for i in range(200):
  if i<5:
   ts=[np.array(t,'i8') for t in [[0],[0,30001],[0,1000,30000,30000,30001],[0,1000,30000],[0,1000,1000,2000,30000,40000]]][i]
  else:
   ts=np.cumsum(rng.choice([0,1,50,100,500,1000,2000,2001,31000],size=int(rng.integers(2,300)))).astype('i8')
  q=np.empty(len(ts),dtype=v1.QT);q['t']=ts;q['b']=200000+np.cumsum(rng.integers(-30,31,len(ts)));q['a']=q['b']+rng.integers(1,20,len(ts))
  for f in sorted({0,len(q)//2,len(q)-1}):
   z,*m=v1.oracle(q['t'],q['b'],q['a'],f);m=np.asarray(m,'i8');g=np.empty((2,12),'f8');gm=np.empty(5,'i8')
   assert a.path(q.ctypes.data,len(q),f,g.ctypes.data,gm.ctypes.data)
   np.testing.assert_array_equal(m,gm);np.testing.assert_array_equal(z,g);pts+=29
   for side in (0,1):
    for elapsed in [-1,0,1000,30000,30001]:
     ca=int(z[side,0])-1 if np.isfinite(z[side,0]) else -5
     es=int(ts[f])+elapsed
     data=pd.DataFrame({'original_row':[1],'side':['SELL' if side else 'BUY'],'aligned_net_cents':[ca],'reference_hold_ms':[elapsed],'entry_time_msc':[int(ts[f])],'exit_time_msc':[es]})
     expected=v1.ledger(data,1,np.array([[f,f+1,1,1]],'i8'),z.reshape(1,2,12),m[None,:]).iloc[0][fields].to_numpy(dtype='f8')
     got=np.empty(11,'f8')
     assert a.grade(side,ca,int(ts[f]),es,f+1,z.ctypes.data,m.ctypes.data,got.ctypes.data)
     np.testing.assert_array_equal(got,expected);grades+=11
 print('V1 fused oracle exact fields',pts,'scalar grade exact fields',grades,'including exact deadlines, duplicates, gaps, empty marks, incomplete maturity, both directions')
