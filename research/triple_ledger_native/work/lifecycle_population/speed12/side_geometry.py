"""Single-row original V13/V14/V15 feature geometry with byte-level oracle."""
import ctypes as C
import numpy as np
import hashlib
from pathlib import Path
P=C.c_void_p;I=C.c_int;D=Path(__file__).resolve().parent
L=C.CDLL(str(D/'graph.so'))
for name,args in [('tl_v13_transform',[P,I,P]),('tl_v13_pack',[P,I,I,P]),('tl_v14_pack',[P,I,I,P]),('tl_v15_pack',[P,P,I,I,I,I,P])]:
    f=getattr(L,name);f.argtypes=args;f.restype=None if name.endswith('transform') else I
def eligible(x,width,s):return isinstance(x,np.ndarray) and x.shape==(1,width) and x.dtype==np.float32 and x.flags.c_contiguous and s in (0,1)
def wrapper(old,kind,parity,stats):
    def check(out,ref):
        if out.shape!=ref.shape or out.dtype!=ref.dtype or out.tobytes()!=ref.tobytes():raise RuntimeError('V%d geometry mismatch'%kind)
        stats[f'v{kind}_checked']+=1
    def b(x,mask,s):
        if not eligible(x,52 if kind==13 else 72,s) or np.size(mask)!=1:return old(x,mask,s)
        m=int(np.asarray(mask).reshape(-1)[0]);o=np.empty((1,86 if kind==13 else 103),'f4')
        if kind==13:
            z=np.empty_like(x);L.tl_v13_transform(x.ctypes.data,s,z.ctypes.data);u=np.tanh(z)
            rc=L.tl_v13_pack(u.ctypes.data,m,s,o.ctypes.data)
        else:
            u=np.tanh(x);rc=L.tl_v14_pack(u.ctypes.data,m,s,o.ctypes.data)
        if rc!=1:raise RuntimeError('native side basis ABI')
        if parity:check(o,old(x,mask,s))
        stats[f'v{kind}_native']+=1
        return o
    def feat(x,z,a,ix,s):
        if not eligible(x,72,s) or not eligible(z,84,s) or np.asarray(ix).shape!=(1,) or int(ix[0])!=0:return old(x,z,a,ix,s)
        u=np.tanh(x);t=np.tanh(z);o=np.empty((1,173),'f4')
        if L.tl_v15_pack(u.ctypes.data,t.ctypes.data,int(a['pop'][0]),int(a['mask'][0]),int(a['pad'][0]),s,o.ctypes.data)!=1:raise RuntimeError('native V15 feature ABI')
        if parity:check(o,old(x,z,a,ix,s))
        stats['v15_native']+=1
        return o
    return feat if kind==15 else b
PINS={13:('218e93e1f6fe4c4e8d2b1b840188bd2ae9d2e8af5de26b5be9e3666f4ff5e99a','68ab0eac47639db01dd3956f5abe98580ec36394d56c1118dcafbae241b3a0d7'),14:('932a4d3763c2fbe56daff7099ce3b5932c3227a322c6eff414e753e728a20a95','3c4fd2303c4a2b4b54fa394df5f4929d1ef87187264578a7cf072753f506810f'),15:('14712640ac37668d78a9fb72f6b6185e516121f8089317150f3926f60f9007d4','8d20fba01b48521b1a3d742117beaa0b9e4e1262740a41a8cd6df2f3c61c98a2')}
def install(ns,root,parity,stats):
    for k,hs in PINS.items():
        for p,h in zip((root/f'v{k}_source.py',root/f'original_v{k}/research.py'),hs):
            if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise RuntimeError('unqualified '+str(p))
        r=ns[f'v{k}'].r;name='features' if k==15 else 'basis';old=r[name]
        r[name]=wrapper(old,k,parity,stats)
