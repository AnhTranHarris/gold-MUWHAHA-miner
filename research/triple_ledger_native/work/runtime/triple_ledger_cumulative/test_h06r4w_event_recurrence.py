from h06r4w_event_connection import MatureMemory,U
import numpy as np
rng=np.random.default_rng(41221);checks=0
for s in (0,1):
    t=np.cumsum(rng.integers(0,1500,1000,dtype='i8'));dt=t+5000;cash=rng.integers(-700,700,len(t),dtype='i4');oracle=rng.integers(-100,1500,len(t),dtype='i4');known=rng.random(len(t))>.2
    z=dict(f=np.arange(len(t)),t=t,dt=dt,s=np.full(len(t),s,'i1'),ref=cash[:,None],rk=known[:,None],oracle=oracle)
    _,want,_,_=U['memoryrun'](z,{}, {},{});m=MatureMemory();k=0
    for i,d in enumerate(dt):
        while k<len(t) and t[k]+32000<d:m.add(int(t[k]+32000),int(cash[k]),int(oracle[k]),bool(known[k]));k+=1
        np.testing.assert_array_equal(m.at(int(d)),want[i]);checks+=8
print('PASS original incremental recurrence',checks,flush=True)
