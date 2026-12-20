"""Independent, deliberately slow check-only finite sum oracle."""
import math
import numpy as np
HORIZON=3_600_000
HALF=1_800_000
class R62Reference:
    def __init__(self):self.impulses=[];self.last=-1
    def observe(self,now,origin,g,s,p,y,valid):
        if not valid or now-origin>=HORIZON:return
        z=[0.]*6
        z[s]=1.
        z[2+s]=float(np.float32(y[s]>0)-np.float32(p[s]))
        w=int(y[1]>y[0])
        if y[w]>0 and y[0]!=y[1]:
            z[4]=(1. if w else -1.)*math.tanh(abs(float(y[1])-y[0])/100.);z[5]=1.
        self.impulses.append((origin,now,g,z))
    def read(self,now,g):
        assert now>=self.last;self.last=now
        self.impulses=[x for x in self.impulses if now-x[0]<HORIZON]
        return np.array([math.fsum(z[i]*math.exp2(-(now-when)/HALF) for _,when,key,z in self.impulses if key==g) for i in range(6)])
    def decide(self,now,g,s,score,th):
        a=self.read(now,g)
        delta=float(np.float32(score))+.40*(a[3]/(a[1]+50)-a[2]/(a[0]+50))+.08*a[4]/(a[5]+80)
        return 1-s if (delta if s==0 else -delta)>float(np.float32(th)) else s
