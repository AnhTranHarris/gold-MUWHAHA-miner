"""Exact inherited source packets, no new predictor or historical offer inputs.

Native callbacks directly replace the two original static callback functions.
The signed legacy R99 mask is confined to frozen inference. Genuine 9-bit
provenance remains in original source output and the recipient connection.
"""
from pathlib import Path
import ctypes as C, struct, os, sys, json, hashlib
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get('TL_INHERITED_RUNTIME',HERE.parent/'runtime/triple_ledger_cumulative')).resolve()
sys.path.insert(0,str(ROOT))
P=C.c_void_p;I=C.c_int;L=C.c_int64
def ptr(a): return a.ctypes.data
def pack(dst):
    """Pack original immutable coefficients losslessly, reject unhandled trees."""
    b=Path(dst)
    # Hash only the immutable model artifacts used by this packet; protected
    # source manifests are authoritative. Refuse missing/mismatching banks.
    for d,patterns in [('original_v12',('heads_*_*.npz','path_heads_*.npz')),('original_v16',('heads_*_*.npz','policy_heads_*_*.npz','tree*.txt'))]:
        root=ROOT/d
        pins={name:sha for sha,name in (line.split(maxsplit=1) for line in (root/'SHA256SUMS').read_text().splitlines())}
        for pattern in patterns:
            for q in root.glob(pattern):
                if q.name not in pins or hashlib.sha256(q.read_bytes()).hexdigest()!=pins[q.name]:raise ValueError(f'original bank SHA mismatch: {q}')
    with b.open('wb') as f:
        def put(x): f.write(np.ascontiguousarray(x,dtype='<f4').tobytes())
        def count(x): f.write(struct.pack('<I',x))
        count(0x53524333)
        r=ROOT/'original_v16';h=np.load(r/'heads_0_2.npz');put(h['projection']);put(h['phase'])
        for m in range(2,10):
            r12=ROOT/'original_v12'
            for mode in range(2):
                h=np.load(r12/f'heads_{mode}_{m}.npz')
                for s in range(2):
                    for k in ('probe','local','actual','virtual'):put(h[f'{s}_{k}'])
            h=np.load(r12/f'path_heads_{m}.npz')
            for s in range(2):
                for k in ('path','exclusive'):put(h[f'{s}_{k}'])
            for mode in range(2):
                h=np.load(r/f'heads_{mode}_{m}.npz'); j=np.load(r/f'policy_heads_{mode}_{m}.npz')
                for s in range(2):
                    for k in ('corr','direct','actual','virtual'):put(h[f'{k}{s}'])
                    for k in ('direct','actual','virtual'):put(j[f'{k}{s}'])
                    ts=(r/f'tree{s}_{mode}_{m}.txt').read_text().split('\nTree=')[1:]
                    count(len(ts))
                    for t in ts:
                        a=dict(x.split('=',1) for x in t.splitlines() if '=' in x)
                        feat=list(map(int,a['split_feature'].split()));n=len(feat)
                        l=list(map(int,a['left_child'].split()));rr=list(map(int,a['right_child'].split()))
                        threshold=list(map(float,a['threshold'].split()));types=list(map(int,a['decision_type'].split()))
                        assert all(k==2 for k in types) and int(a['num_cat'])==0 and n==int(a['num_leaves'])-1
                        count(n)
                        for z in zip(feat,l,rr,threshold):f.write(struct.pack('<iiid',*z))
                        v=list(map(float,a['leaf_value'].split()));assert len(v)==n+1
                        f.write(struct.pack('<'+'d'*len(v),*v))
    return b
class Packet:
    def __init__(self):
        self.lib=C.CDLL(str(HERE/'source_packet.so'))
        self.lib.route_load.argtypes=[C.c_char_p];self.lib.route_load.restype=I
        self.lib.native_r61_static.argtypes=[I,I,P,P,P];self.lib.native_r61_static.restype=I
        self.lib.native_r99_static.argtypes=[I,P,P,P,P];self.lib.native_r99_static.restype=I
        self.lib.native_r99_fallback.argtypes=[P];self.lib.native_r99_fallback.restype=None
        self.lib.native_r99_calls.restype=C.c_uint64;self.lib.native_r99_fallbacks.restype=C.c_uint64
        self.lib.native_r99_step.argtypes=[P,P,P,L,L,P,P,P,P,P,P,P];self.lib.native_r99_step.restype=I
        assert self.lib.route_load(os.fsencode(pack(HERE/'compiled_bank.bin')))==1
        self.lib.adviser_loss_load.argtypes=[C.c_char_p];self.lib.adviser_loss_load.restype=I
        self.lib.native_advisers.argtypes=[I,I,I,I,P,P,P,P];self.lib.native_advisers.restype=I
        path=HERE/'compiled_loss.bin';r=ROOT/'original_r99/frozen_loss_models'
        receipt=json.loads((ROOT.parent/'tl_run_results/inherited_dual_entry/m07_loss_entry.json').read_text())
        paths=[r/'policy_heads_1_7.npz',r/'r61_loss_heads.npz']
        for q,k in zip(paths,('loss_model_sha256','loss_r61_model_sha256')):
            assert hashlib.sha256(q.read_bytes()).hexdigest()==receipt[k]
        h=np.load(paths[0]);a=np.load(paths[1])
        with path.open('wb') as f:
            for s in range(2):
                for k in ('direct','actual','virtual'):f.write(np.ascontiguousarray(h[f'{k}{s}'],dtype='<f4').tobytes())
            for s in range(2):
                for k in ('probe','local','actual','virtual'):f.write(np.ascontiguousarray(a[f'{s}_{k}'],dtype='<f4').tobytes())
        assert self.lib.adviser_loss_load(os.fsencode(path))
        self.adviser_calls=0
    def adviser(self,m,group,available,eligible,b99,b61):
        b99=np.ascontiguousarray(b99,'f4');b61=np.ascontiguousarray(b61,'f4')
        assert b99.shape==(2,239) and b61.shape==(2,161)
        v=np.empty((1,3,2,56),'f4');valid=np.empty(v.shape,'u1')
        assert self.lib.native_advisers(m,group,available,eligible,ptr(b99),ptr(b61),ptr(v),ptr(valid))
        self.adviser_calls+=1
        return v,valid
    def share_advisers(self,ns):
        import inherited_dual_entry.forward_entry as forward
        original=forward.infer
        # Authenticated original catalog banks are loaded by ForwardEntryBank.
        # Verify the actual reference banks are the same native packed banks
        # once per source fold; no silent stale or unsupported model reuse.
        verified=set()
        def infer(a,b,h99,h61,l99,l61,eligible):
            r=ns['v16'].rows[-1];m=int(ns['v16'].month);d=int(r['d'])
            assert a['f'].shape==(1,) and int(a['f'][0])==d+1 and np.array_equal(a['f'],b['f'])
            if m not in verified:
                for h,src in ((h99,ROOT/f'original_v16/policy_heads_1_{m}.npz'),(h61,ROOT/f'original_v12/heads_1_{m}.npz')):
                    with np.load(src) as z:
                        assert set(h)==set(z.files) and all(np.array_equal(h[k],z[k]) for k in h)
                verified.add(m)
            available=bool(b['available'][0]);g=int(b['g'][0]);b99=np.asarray(r['x'][140:618],'f4').reshape(2,239)
            if available:
                row=ns['v12'].rows[d];assert row['decision']==d and row['dt']==r['dt'] and row['g']==g
                b61=np.asarray(row['x'][220:542],'f4').reshape(2,161)
            else:b61=np.zeros((2,161),'f4')
            return self.adviser(m,g,available,bool(eligible[0]),b99,b61)
        forward.infer=infer
        return original
    def register_reference(self,reference):
        from v16_frozen_domain import original_frozen_mask
        callback=C.CFUNCTYPE(I,P,P,P)
        def orig(x,mask,out):
            def view(ptr,dtype,n):return np.ctypeslib.as_array((dtype*n).from_address(ptr))
            a=dict(x=view(x,C.c_float,140).reshape(1,140),mask=original_frozen_mask(view(mask,C.c_int32,2)).reshape(1,2))
            z=view(out,C.c_float,478).reshape(2,239)
            for side in (0,1):z[side]=reference.r['basis'](a,side)[0]
            return 1
        self.fallback=callback(orig);self.lib.native_r99_fallback(C.cast(self.fallback,P))
    def r61(self,m,g,dc,x):
        o=np.empty(631,'f8');a=np.ascontiguousarray(dc,'f4');b=np.ascontiguousarray(x,'f4');assert self.lib.native_r61_static(m,g,ptr(a),ptr(b),ptr(o));return o.astype('f4')
    def r99(self,m,x,mask,p):
        o=np.empty(790,'f8');a=np.ascontiguousarray(x,'f4');b=np.ascontiguousarray(mask,'i4');c=np.ascontiguousarray(p,'i4');assert self.lib.native_r99_static(m,ptr(a),ptr(b),ptr(c),ptr(o));return o.astype('f4')
    def step(self,owner,m,d,dt,t,mask,p,x):
        if owner.month!=m:owner.reset(m)
        if d in owner.ids or (owner.times and dt<owner.times[-1]):raise ValueError('V16 order')
        mask=np.ascontiguousarray(mask,'i4');p=np.ascontiguousarray(p,'i1');z=np.ascontiguousarray(x,'f4')
        out=np.empty((2,16),'i4');pre=np.stack([owner.fixed.copy(),owner.pc.copy()])
        branch=np.empty((2,7,2),'f4');th=np.ascontiguousarray([owner.th[mode,m] for mode in range(2)],'f8');fb=np.ascontiguousarray([owner.fb[mode,m] for mode in range(2)],'u1')
        assert self.lib.native_r99_step(ptr(owner.slots),ptr(owner.fixed),ptr(owner.pc),dt,t,ptr(mask),ptr(p),ptr(z),ptr(th),ptr(fb),ptr(out),ptr(branch))==1
        owner.ids[d]=len(owner.rows);owner.times.append(dt);owner.rows.append(dict(d=d,dt=dt,t=t,mask=mask.copy(),p=p.copy(),x=z.copy(),y=np.array([0,-2147483648,-2147483648,-1,-1],'i4'),mature=False,pre=pre,branch=branch));return out.ravel()
    def install(self,ns):
        # Source C++ invokes these addresses directly. No per-packet Python
        # dispatch, temporary NumPy arrays or LightGBM prediction wrapper.
        old61=ns['v12_cb'];old99=ns['v16_cb']
        self.register_reference(ns["v16"])
        ns['v12_cb']=ns['V12CB'](('native_r61_static',self.lib))
        ns['v16_cb']=ns['V16CB'](('native_r99_static',self.lib))
        # The original live recipient port must still observe every offer.
        # Only the internal 32 state-policy calls become one native call.
        owner=ns['v16'];owner.step_legacy=lambda *args:self.step(owner,*args)
        self.share_advisers(ns)
        return old61,old99
