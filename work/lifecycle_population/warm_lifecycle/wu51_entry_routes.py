"""Native policy scheduling for original V14/V15. Independent BUY, SELL and
all original route branches, slots, parent occupancy and counters retained.
Only the per-mode admission loop is moved; source heads & teachers untouched.
"""
from pathlib import Path
from collections import Counter
import ctypes as C,heapq,bisect,os
import numpy as np
P=C.c_void_p;I=C.c_int;L=C.c_int64
lib=C.CDLL(str(Path(__file__).with_name('_wu51_entry_routes.so')))
lib.tl_wu51_v14.argtypes=[I,I,I,L,L,I,I]+[P]*5;lib.tl_wu51_v14.restype=I
lib.tl_wu51_v15.argtypes=[L,L,I,I,I]+[P]*7;lib.tl_wu51_v15.restype=I
STATS=Counter()
def ptr(a):return a.ctypes.data

def install14(v):
    from v14_source import CFG
    assert [(k,a,c,w) for _,k,a,c,w in CFG]==[(0,1,0,False),(0,2,0,False),(1,3,0,False),(2,3,1,False),(2,3,1,True),(2,3,1,True),(3,3,1,True),(3,3,2,False)]
    cache={m:np.ascontiguousarray([v.th[i,m] for i in range(2)],dtype='f8') for m in range(1,10)}
    def policy(m,pop,mask,dt,t,d,f,x,p):
        if m!=v.month:v.reset(m)
        assert d not in v.byid and f==d+1
        slots=np.asarray(v.slots,'i8');last=np.asarray(v.last,'i8');out=np.empty(16,'i4');z=np.ascontiguousarray(x[351:417],'f4').reshape(2,33)
        for mode in range(2):
            parent=int(p[mode]);ends=v.parent_ends[mode]
            if parent>=0:
                while ends and ends[0]<dt:heapq.heappop(ends)
                if len(ends)==2:v.full_dt[mode].append(dt);v.full[mode].append(d)
                heapq.heappush(ends,t+30000)
            k=mode*8
            assert lib.tl_wu51_v14(m,pop,mask,dt,t,f,parent,*map(ptr,(z[mode],cache[m][mode],slots[k:k+8],last[k:k+8],out[k:k+8])))
        v.slots=slots.tolist();v.last=last.tolist();v.byid[d]=dict(m=m,pop=pop,mask=mask,dt=dt,t=t,p=p.copy(),o=out.copy(),y=None)
        STATS['v14_events']+=1;STATS['v14_routes']+=16
        return out
    v.policy=policy

def install15(v):
    from v15_source import CFG,CFG2
    assert [tuple(c[1:]) for c in CFG]==[(0,1,0,0),(0,2,0,0),(1,3,0,1),(2,3,1,1),(3,3,1,1),(2,3,2,2),(2,3,2,2),(3,3,2,2)]
    assert [x[1] for x in CFG2]==[0,1,2,2]
    cache={m:(np.ascontiguousarray([v.th[i,m] for i in range(2)],'f8'),np.ascontiguousarray([v.fallback[i,m] for i in range(2)],'u1')) for m in range(1,10)}
    def policy(m,pop,mask,old,dt,t,d,f,x,p):
        if m!=v.month:v.reset(m)
        assert d not in v.byid and f==d+1
        slots=np.asarray(v.slots,'i8');last=np.asarray(v.last,'i8');out=np.empty(30,'i4');z=np.ascontiguousarray(x[661:887],'f4').reshape(2,113);snap=[]
        mask=int(mask);old=int(old);new=int(bool(mask&63))+2*int(bool(mask>>6));rev=int(bool(old&1))+2*int(bool(old&8));e=np.array([new if pop==3 else 0,new if pop==3 else rev if pop==2 else 0,new if pop==3 else 3],'i4')
        th,fb=cache[m]
        for mode in range(2):
            parent=int(p[mode]);ps=v.parent_slot[mode];pl=v.parent_last[mode];pf,pr=v.occupancy(ps,dt);press=min(2,max(0,(len(v.offer_dt[mode])-bisect.bisect_left(v.offer_dt[mode],dt-90000))//3));state=((len(pf)-1)*4+pr)*3+press
            out[24+3*mode:27+3*mode]=[len(pf),state,press];snap.append((ps.copy(),pl,len(v.offer_ids[mode])))
            if parent>=0:
                assert pf and f!=pl,'original fixed parent schedule exceeds capacity';ps[pf[0]]=t+30000;v.parent_last[mode]=f;v.offer_dt[mode].append(dt);v.offer_ids[mode].append(d)
            k=12*mode
            assert lib.tl_wu51_v15(dt,t,f,parent,press,*map(ptr,(e,z[mode],th[mode],fb[mode],slots[k:k+12],last[k:k+12],out[k:k+12])))
        v.slots=slots.tolist();v.last=last.tolist();v.byid[d]=dict(m=m,pop=pop,mask=mask,old=old,dt=dt,t=t,p=p.copy(),o=out.copy(),snap=snap,y=None)
        STATS['v15_events']+=1;STATS['v15_routes']+=24
        return out
    v.policy=policy

def install(ns):
    # V16 is ALREADY natively packeted in the protected cooperative path.
    # V13 uses the inherited exact native router packet, preserving owner handles.
    from .feature_packet_reuse import install_route13
    install_route13(ns['v13']);install14(ns['v14']);install15(ns['v15'])
