"""Independent direct sum of surviving received contributions. QC only."""
import numpy as np
class Reference:
    def __init__(self,typ):
        self.typ=typ;self.rate=.99 if typ==0 else .985;self.ord={};self.total=0;self.rows=[];self.now=-1;self.last=-1
    def advance(self,now):
        assert now>=self.now;self.now=now
        self.rows=[r for r in self.rows if now-r[0]<3600000]
    def add(self,now,t,g,p,y,valid):
        self.advance(now);assert self.last<=t<=now;self.last=t
        if not valid or now-t>=3600000:return
        value=-np.log(np.maximum(1e-5,p if y[0] else 1-p)) if self.typ==0 else y-p
        self.ord[g]=self.ord.get(g,0)+1;self.total+=1
        self.rows.append((t,g,self.ord[g],self.total,value.copy()))
    def read(self,now,g,p):
        self.advance(now);c=0.;s=np.zeros_like(p);gc=0.;glob=np.zeros_like(p)
        for _,k,i,j,v in self.rows:
            if g==k:
                w=self.rate**(self.ord[g]-i);c+=w;s+=w*v
            if self.typ==0:
                w=.999**(self.total-j);gc+=w;glob+=w*v
        if self.typ:
            return p+s/(c+30)
        err=(s+20*glob/max(gc,1))/(c+20);w=np.exp(-20*err);return np.array([(w*p).sum()/max(w.sum(),1e-30)])
