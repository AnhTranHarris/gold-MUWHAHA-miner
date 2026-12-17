"""Exact original V17 branch teacher, chronological reservation state and bounded 90s local simulation."""
import bisect,ctypes as C,os
from pathlib import Path
import numpy as np
from collections import Counter
P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
lib=C.CDLL(str(Path(__file__).with_name('v17_branch.so')))
lib.v17_target.argtypes=[I]+[P]*8;lib.v17_target.restype=None
STATS=Counter()
def install():
 from v17_source import OriginalV17
 oldp=OriginalV17.policy;oldt=OriginalV17.teach
 parity=os.getenv('TL_V17_PARITY')=='1'
 def policy(self,m,d,dt,t,pop,p,z):
  if m!=self.month:
   self._branch_slots=np.full((2,3),-1,'i8');self._times17=[]
  out=oldp(self,m,d,dt,t,pop,p,z);r=self.rows[-1]
  r['branch_pre']=self._branch_slots.copy();r['branch_sc']=np.empty((2,7,2),'f4')
  for mode in range(2):
   th=self.th[mode,m][5];sc=z[1202+76*mode:1216+76*mode].astype('f4').reshape(7,2)
   if self.fb[mode,m][5]:sc.fill(0);th=np.full(2,np.inf)
   r['branch_sc'][mode]=sc
   self.step(dt,t,int(p[mode]),ptr(sc),ptr(th),0,3,ptr(self._branch_slots[mode]))
  self._times17.append(dt)
  return out
 def teach(self,m,d,kind,y):
  i=self.ids[d];r=self.rows[i];r['y']=y.copy();r['mature']=True
  if not kind:return None
  end=bisect.bisect_right(self._times17,r['dt']+90000);rows=self.rows[i:end]
  assert all(x['mature'] for x in rows if x['t']-x['dt']<=2000),'premature branch'
  a={k:np.ascontiguousarray([v[k] for v in rows],dt) for k,dt in [('dt','i8'),('t','i8'),('p','i1'),('y','i4')]}
  out=np.empty((2,6),'f8')
  for mode in range(2):
   th=np.asarray(self.th[mode,m][5],'f8')
   if self.fb[mode,m][5]:th=np.full(2,np.inf)
   p=np.ascontiguousarray(a['p'][:,mode]);sc=np.ascontiguousarray([v['branch_sc'][mode] for v in rows],'f4')
   lib.v17_target(len(rows),*map(ptr,(a['dt'],a['t'],p,sc,th,a['y'],r['branch_pre'][mode],out[mode])))
  out=out.ravel();STATS['targets']+=1;STATS['rows']+=len(rows);STATS['original_rows']+=len(self.rows)
  if parity:
   np.testing.assert_array_equal(out,oldt(self,m,d,kind,y));STATS['parity']+=1
  return out
 OriginalV17.policy=policy;OriginalV17.teach=teach
 return STATS
