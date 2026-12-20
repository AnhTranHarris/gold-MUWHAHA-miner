"""Independent finite-window reference, original fixed-route differential, expiry boundaries."""
import ctypes as C, heapq, json, math, os
from pathlib import Path
import numpy as np
from reference import R62Reference,HORIZON,HALF
D=Path(__file__).resolve().parent
P=C.c_void_p;I=C.c_int;L=C.c_int64
def bind(lib,defs):
    for name,args,restype in defs:
        f=getattr(lib,name);f.argtypes=args;f.restype=restype
    return lib
r62=bind(C.CDLL(str(D/'r62_finite.so')),[('v12_stream_new',[],P),('v12_stream_free',[P],None),('v12_stream_observe_finite',[P,L,L,I,I,P,P,I],I),('v12_stream_decide',[P,L,I,I,C.c_float,C.c_float],I),('v12_stream_read',[P,L,I,P],I),('v12_stream_stat',[P,I],C.c_size_t)])
def router(path):
    return bind(C.CDLL(str(path)),[('v13_router_new',[I],P),('v13_router_free',[P],None),('v13_router_step',[P,L,L,I,I,I,P,P,P,P,I],I),('v13_router_mature',[P,I,I,I,I],I),('v13_router_stat',[P,I],C.c_size_t)])
v13=router(D/'v13_finite.so')
v13.v13_router_read.argtypes=[P,L,I,P];v13.v13_router_read.restype=I
old=router(D.parent/'bounded_memory/v13_compact.so')
ptr=lambda x:x.ctypes.data
rng=np.random.default_rng(620013)
epoch=1_789_000_000_000
# Exact cutoff, no influence after 1 hour, no stale resurrection or future origin.
h=r62.v12_stream_new();p=np.array([.3,.4],'f4');y=np.array([100,-50],'i4');z=np.empty(6,'f8')
assert r62.v12_stream_observe_finite(h,epoch+32000,epoch,0,0,ptr(p),ptr(y),1)==1
assert r62.v12_stream_read(h,epoch+HORIZON-1,0,ptr(z)) and z[0]>0
assert r62.v12_stream_read(h,epoch+HORIZON,0,ptr(z)) and not z.any()
assert r62.v12_stream_observe_finite(h,epoch+HORIZON,epoch,0,0,ptr(p),ptr(y),1)==2
assert r62.v12_stream_observe_finite(h,epoch+HORIZON,epoch+HORIZON+1,0,0,ptr(p),ptr(y),1)==0
assert r62.v12_stream_read(h,epoch+HORIZON,0,ptr(z)) and not z.any()
assert r62.v12_stream_decide(h,epoch+HORIZON-1,0,0,.5,.1)==-3
r62.v12_stream_free(h)
# R62 randomized received-order oracle, including out-of-order origins and stale arrivals.
h=r62.v12_stream_new();ref=R62Reference();now=epoch;decisions=6000;maxerr=0.
for i in range(decisions):
    now+=int(rng.integers(4000,23000))
    if i%777==0:now+=HORIZON
    origin=now-int(rng.integers(32000,120000) if i%19 else rng.integers(HORIZON-1000,HORIZON+10000))
    g=int(rng.integers(0,4));side=int(rng.integers(0,2));valid=int(rng.integers(0,4)>0)
    p=rng.random(2).astype('f4');y=rng.integers(-200,201,2,dtype='i4')
    ret=r62.v12_stream_observe_finite(h,now,origin,g,side,ptr(p),ptr(y),valid)
    assert ret==(2 if valid and now-origin>=HORIZON else 1)
    ref.observe(now,origin,g,side,p,y,valid)
    q=int(rng.integers(0,4));s=int(rng.integers(0,2));score=np.float32(rng.normal(0,.2));th=np.float32(rng.uniform(.01,.25))
    got=r62.v12_stream_decide(h,now,q,s,score,th)
    assert got==ref.decide(now,q,s,score,th)
    assert r62.v12_stream_read(h,now,q,ptr(z))
    want=ref.read(now,q);maxerr=max(maxerr,float(np.max(np.abs(z-want))))
    np.testing.assert_allclose(z,want,rtol=2e-10,atol=1e-10)
stats=[r62.v12_stream_stat(h,k) for k in range(7)]
assert stats[0]+stats[2]==stats[4] and stats[2]>0 and stats[3]>0
r62.v12_stream_free(h)

class V13Oracle:
    def __init__(self,adapt):
        self.adapt=adapt;self.slots=[-1]*3;self.lastfill=-1;self.rows={};self.history=[];self.receive_order=0
    @staticmethod
    def cell(r,s):
        z=(r['mask']>>(3*s))&7
        form=0 if z&1 else 1 if z&2 else 2 if z&4 else 3
        return 12*s+form+4*((r['dt']//21600000)%3)
    def mature(self,f,valid,y0,y1):
        r=self.rows[f];assert not r.get('taught');r.update(taught=True,valid=valid,y=(y0,y1),order=self.receive_order);self.receive_order+=1
    def state(self,k,dt):
        return np.array([math.fsum(v[i]*math.exp2(-(dt-when)/HALF) for origin,when,key,v in self.history if key==k and dt-origin<HORIZON) for i in range(5)])
    def step(self,dt,t,f,parent,mask,score,win,cash,th,allow):
        self.history=[x for x in self.history if dt-x[0]<HORIZON]
        due=[(id,r) for id,r in self.rows.items() if r['t']+32000<=dt and r.get('taught')]
        # All effective contributions are applied at the same received decision frontier.
        for id,r in due:
            s=r['selected'];yy=r['y']
            if self.adapt and s>=0 and r['valid'] and dt-r['t']<HORIZON:
                b=int(yy[1]>yy[0]);duel=yy[b]>0 and yy[0]!=yy[1]
                for side in (0,1):
                    if side!=s and not duel:continue
                    v=[0.]*5
                    if side==s:
                        v[:3]=[1.,float(np.float32(yy[s]>0)-np.float32(r['win'][s])),math.asinh(yy[s]/100.)-float(r['cash'][s])]
                    if duel:v[3:]=[1.,(b==side)-.5]
                    self.history.append((r['t'],dt,self.cell(r,side),v))
            del self.rows[id]
        r=dict(dt=dt,t=t,mask=mask,win=win,cash=cash,selected=-1)
        side=parent
        if side<0:
            best=-1e30
            for k in (0,1):
                if not allow&(1<<k) or not ((mask>>(3*k))&7):continue
                u=float(score[k])
                if self.adapt:
                    a=self.state(self.cell(r,k),dt)
                    u+=.15*a[1]/(a[0]+30)+.05*a[2]/(a[0]+30)+.07*a[4]/(a[3]+30)
                d=u-float(th[k])
                if d>=0 and d>best:side=k;best=d
        if side>=0 and f!=self.lastfill:
            k=next((i for i,x in enumerate(self.slots) if x<dt),3)
            if k<3:
                if t-dt>2000:self.slots[k]=dt+2000
                else:r['selected']=side;self.slots[k]=t+30000;self.lastfill=f
        self.rows[f]=r
        return r['selected']
def test_v13(adapt,n,mode):
    h=v13.v13_router_new(adapt);legacy=old.v13_router_new(adapt) if (not adapt or mode=='before_expiry') else None
    ref=V13Oracle(adapt);now=epoch;deliver=[];maxerr=0.;out=np.empty(5,'f8')
    for i in range(n):
        now+=int(rng.integers(4000,15000)) if mode!='before_expiry' else 4000
        if mode!='before_expiry' and i%1011==0:now+=HORIZON
        while deliver and deliver[0][0]<=now:
            _,f,valid,y0,y1=heapq.heappop(deliver)
            assert v13.v13_router_mature(h,f,valid,y0,y1)==1
            ref.mature(f,valid,y0,y1)
            if legacy:assert old.v13_router_mature(legacy,f,valid,y0,y1)==1
        t=now+int(rng.integers(0,2800));f=i+1;par=int(rng.integers(-1,2));mask=int(rng.integers(0,64));allow=int(rng.integers(1,4))
        sc=rng.normal(0,.3,2).astype('f4');w=rng.random(2).astype('f4');cash=rng.random(2).astype('f4');th=rng.normal(0,.3,2).astype('f8')
        args=(now,t,f,par,mask,ptr(sc),ptr(w),ptr(cash),ptr(th),allow)
        a=v13.v13_router_step(h,*args)
        want=ref.step(now,t,f,par,mask,sc,w,cash,th,allow)
        assert a==want,(i,a,want)
        if legacy:assert a==old.v13_router_step(legacy,*args)
        if adapt and i%37==0:
            for k in range(24):
                assert v13.v13_router_read(h,now,k,ptr(out))
                want=ref.state(k,now);maxerr=max(maxerr,float(np.max(np.abs(out-want))))
                np.testing.assert_allclose(out,want,atol=1e-10,rtol=2e-10)
        delay=32000 if mode=='before_expiry' else int(rng.integers(31000,95000))
        yy=rng.integers(-300,301,2);heapq.heappush(deliver,(t+delay,f,int(rng.integers(0,2)),int(yy[0]),int(yy[1])))
    stats=[v13.v13_router_stat(h,k) for k in range(11)]
    if adapt and mode!='before_expiry':
        assert stats[5]>0 and stats[10]>0
        assert stats[3]+stats[5]==stats[7]
    if not adapt:assert stats[3]==stats[4]==stats[7]==0
    v13.v13_router_free(h)
    if legacy:old.v13_router_free(legacy)
    return dict(mode=mode,adaptive=bool(adapt),decisions=n,stats=stats,max_abs_state_error=maxerr,legacy_exact=bool(legacy))
results=[test_v13(0,12000,'fixed_late'),test_v13(1,8000,'finite_late'),test_v13(1,800,'before_expiry')]
print(json.dumps(dict(r62=dict(decisions=decisions,stats=stats,max_abs_state_error=maxerr,cutoff='exact',stale_and_future_rejected=True),v13=results),indent=2))
