"""One exact static V18 source packet, separate schedules and adaptive owners."""
from pathlib import Path
import ctypes as C,inspect,textwrap,types,os,hashlib
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent; STATS=Counter()
L=C.CDLL(str(D/'v18_packet.so'))
P=C.c_void_p;kernel=L.tl_v18_static_packet
kernel.argtypes=[P]*10;kernel.restype=C.c_int
def packet(p,sc,qual,probe,ps,g,th,pth):
    a=[np.ascontiguousarray(v,dtype=dt) for v,dt in zip((p,sc,qual,probe,ps,g,th,pth),('i4','f4','f4','f4','f4','f4','f8','f8'))]
    assert [v.shape for v in a[:5]]==[(2,),(5,),(2,),(6,),(5,)]
    assert a[5].ndim==1 and len(a[5])>=1292 and a[6].shape==(2,6,2) and a[7].shape==(2,5,2)
    arms=np.empty((2,11),'i4');comp=np.empty((2,3,7,2),'f4')
    assert kernel(*(v.ctypes.data for v in (*a,arms,comp)))==1
    return arms,comp
def install(v):
    old=v.received
    src=textwrap.dedent(inspect.getsource(type(v).received))
    a="o=[int(self.r['apply'](np.array([b],'i1'),np.array([sc[k]]),self.th[mode,m][j])[0]) for j,k in enumerate((0,0,1,2,3,4))]"
    b="o.extend(int(self.r['apply'](np.array([b],'i1'),np.array([ps[k]]),self.pth[mode,m][k])[0]) for k in range(5));direct=g[1202+76*mode:1216+76*mode].reshape(7,2);comp=self.composite(direct,qual,probe,ps)"
    assert src.count(a)==src.count(b)==1
    anchor=' for mode in (0,1):'
    assert src.count(anchor)==1
    # Frozen CSV threshold storage only; no learned prediction/state caching.
    th={m:np.ascontiguousarray(np.stack([v.th[mode,m] for mode in (0,1)]),'f8') for m in range(1,10)}
    pth={m:np.ascontiguousarray(np.stack([v.pth[mode,m] for mode in (0,1)]),'f8') for m in range(1,10)}
    def shared(self,m,p,sc,qual,probe,ps,g):
        out=packet(p,sc,qual,probe,ps,g,th[m],pth[m])
        STATS['packets']+=1
        if os.getenv('TL_V18_PACKET_PARITY')=='1':
            for mode in (0,1):
                b=int(p[mode])
                ref=[int(self.r['apply'](np.array([b],'i1'),np.array([sc[k]]),self.th[mode,m][j])[0]) for j,k in enumerate((0,0,1,2,3,4))]
                ref.extend(int(self.r['apply'](np.array([b],'i1'),np.array([ps[k]]),self.pth[mode,m][k])[0]) for k in range(5))
                c=self.composite(g[1202+76*mode:1216+76*mode].reshape(7,2),qual,probe,ps)
                assert out[0][mode].tolist()==ref
                assert out[1][mode].tobytes()==c.tobytes()
            STATS['parity']+=1
        return out
    src=src.replace(a,'o=arms[mode,:6].tolist()').replace(b,'o.extend(arms[mode,6:].tolist());comp=static_comp[mode]')
    src=src.replace(anchor,' arms,static_comp=tl_static_packet(self,m,p,sc,qual,probe,ps,g)\n'+anchor)
    scope=dict(type(v).received.__globals__,tl_static_packet=shared)
    exec(compile(src,'<native shared V18 schedules packet>','exec'),scope)
    v.received=types.MethodType(scope['received'],v)
def receipt():return dict(STATS)
