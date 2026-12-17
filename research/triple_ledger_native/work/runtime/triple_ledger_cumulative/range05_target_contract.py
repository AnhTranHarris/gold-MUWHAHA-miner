"""Original reference-relative and hierarchy target geometry from mature R64 source rows.
The inputs are modeled source opportunities, not Actual/Maximum Profit/Maximum Loss settlements.
No estimator fit or policy update; masked targets stay explicitly unavailable.
"""
import numpy as np

def mature_targets(source,y,k,ref,rk):
 y=np.asarray(y,'i4').reshape(1,2,15,3);k=np.asarray(k,bool).reshape(1,2,15,3);ref=np.asarray(ref,'i4').reshape(1,3);rk=np.asarray(rk,bool).reshape(1,3)
 a=dict(y=y,ref=ref)
 # Original R.fit excludes any incomplete menu/reference, not just a single favorable side.
 known=bool(k.all() and rk.all());out=np.zeros((2,15,10),'f4');hier=np.zeros((2,8),'f4')
 if known:
  for side in (0,1):out[side]=source.r['labels'](a,side)[0];hier[side]=source.h['label'](a,side)[0]
 return out,hier,known
