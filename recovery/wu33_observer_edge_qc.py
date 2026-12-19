"""Synthetic gaps, duplicate timestamps and cold-start context. Not trade training."""
import json
import numpy as np
from wu33_observer_qc import Context,QT,feature_hash
from h06r4n_source import N
rng=np.random.default_rng(33021);q=np.empty(1200,QT)
t=1780000000000+np.cumsum(rng.choice([0,1,50,100,250],len(q)));t[600:]+=600000
q['t']=t;q['b']=450000+np.cumsum(rng.integers(-7,8,len(q)));q['a']=q['b']+rng.integers(2,50,len(q))
c=Context(q);c.advance(599);c.capture(600);c.advance(700);state=c.state()
r=Context.restore(state,q[701:],701);checks=0
for j in (701,750,800,900):
 for s in (0,1):
  z,full=N['feature'](q[:j+1],np.array([600],'i4'),np.array([s],'i1'),np.array([-1],'i4'),False)
  assert feature_hash(z,full)==feature_hash(*r.feature(600,j,s));checks+=1
r.advance(1199)
print(json.dumps(dict(quotes=len(q),session_gap_ms=int(q['t'][600]-q['t'][599]),duplicate_timestamps=int(np.count_nonzero(np.diff(q['t'])==0)),reference_feature_cases=checks,checkpoint_bytes=len(state),retained_rows=len(r.q),exact=True)))
