"""WU18: exact original V16 state-feature packet shared across schedule modes.

Only common inputs are shared, never heads, learned weights, model results,
policy state, causal history, source membership or BUY/SELL identity.
"""
from collections import Counter
import ctypes as C
import hashlib,inspect,textwrap,types
from pathlib import Path
import numpy as np

STATS=Counter()
SOURCE='8c12240b41fa6f16914bf944b0a29a7221b8d108b7ec08b02238d979c55bad14'
FEATURE='e0d4097d99a3c9c0714b173a531d92c958489e90316ae3ea54ea8735e004d52a'
DOMAIN='3a942562867c69dba963946bcc8f60934edf88beaef42eda2087c9f422012978'
LIB=None
def pin(f,p):
    if hashlib.sha256(Path(inspect.getfile(f)).read_bytes()).hexdigest()!=p:
        raise RuntimeError('V16 source pin mismatch')
def exact(a,b,label):
    if a.dtype!=b.dtype or a.shape!=b.shape or a.tobytes()!=b.tobytes():
        raise AssertionError(('V16 byte parity',label,a.shape,b.shape))
def native(B):
    global LIB
    n=len(B[0])
    if not 1<=n<=64 or any(type(b) is not np.ndarray or b.shape!=(n,239) or b.dtype!=np.dtype('f4') or not b.flags.c_contiguous for b in B):
        raise ValueError('unexpected qualified V16 basis ABI')
    if LIB is None:
        LIB=C.CDLL(str(Path(__file__).with_name('_v16_state_packet.so')))
        LIB.tl_v16_state_packet.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_void_p]
        LIB.tl_v16_state_packet.restype=C.c_int
    out=np.empty((2,7,n,318),'f4')
    if not LIB.tl_v16_state_packet(B[0].ctypes.data,B[1].ctypes.data,n,out.ctypes.data):
        raise RuntimeError('V16 native feature packet')
    return out

def install_one(owner,verify=False):
    old=owner.static;original=old.__func__;adapter=None
    if original.__module__=='v16_frozen_domain':
        pin(original,DOMAIN);adapter=original.__globals__['original_frozen_mask']
        from v16_source import OriginalV16
        original=OriginalV16.static
    pin(original,SOURCE)
    feature=owner.r['statefeat'];pin(feature,FEATURE);pin(owner.r['basis'],FEATURE)
    src=textwrap.dedent(inspect.getsource(original))
    def sub(a,b):
        nonlocal src
        if src.count(a)!=1:raise RuntimeError(('V16 source hook',a,src.count(a)))
        src=src.replace(a,b,1)
    def packet(B):
        result=native(B);n=result.shape[2]
        STATS['native_feature_packets']+=1;STATS['basis_rows']+=n*2
        STATS['original_state_matrix_builds']+=28
        STATS['native_state_matrix_builds']+=14
        STATS['duplicate_state_matrices_avoided']+=14
        STATS['duplicate_state_coordinates_avoided']+=14*n*318
        STATS['peak_packet_bytes']=max(STATS['peak_packet_bytes'],result.nbytes)
        if verify:
            for s in (0,1):
                for st in range(7):exact(result[s,st],feature(B[s],st),(s,st))
            STATS['state_coordinates_exact']+=result.size
        return result
    def tree_packet(tree,states,j):
        # State is an explicit feature, not a different tree owner. Preserve
        # side and schedule model identity. Tree rows are independent frozen
        # predictions; all seven state rows keep their original order.
        if not len(j):return None,None
        if len(j)==states.shape[1]:
            selected=states;STATS['full_row_index_copies_avoided']+=7
        else:
            selected=np.take(states,j,axis=1)
            STATS['partial_row_index_packets']+=1
        pred=np.asarray(tree.predict(selected.reshape(-1,318),num_threads=1)).reshape(7,len(j))
        STATS['tree_prediction_calls']+=1
        STATS['tree_prediction_calls_avoided']+=6
        STATS['tree_state_row_groups_retained']+=7
        if verify:
            for st in range(7):exact(pred[st],np.asarray(tree.predict(states[st,j],num_threads=1)),('tree',st))
            STATS['tree_scores_exact']+=pred.size
        return selected,pred
    sub("out=[a['x'],*B]", "out=[a['x'],*B];_packet=_packet_build(B) if m>1 else None")
    # These terms are per original side and original schedule, independent of
    # state only. Addition order in the original quality expressions is kept.
    sub("vp=np.clip((b@J[f'virtual{s}'])[:,0],0,1)",
        "vp=np.clip((b@J[f'virtual{s}'])[:,0],0,1);ac1=.30*(np.clip(ac[j,1],0,1)-rt);ac0=.12*np.clip(ac[j,0],-2,8);v0=.25*(vi[j]-.5);ap1=.25*(np.clip(ap[:,1],0,1)-rt);ap0=.10*np.clip(ap[:,0],-2,8);vp0=.20*(vp-.5);_stats['state_invariant_terms_reused']+=36;_selected,_tree=_tree_packet(self.trees[mode,m,s],_packet[s],j)")
    sub("""     F=self.r['statefeat'](b,st);g=F[j]@H[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];sc[j,0,st,s]=quality
     if len(j):sc[j,1,st,s]=self.trees[mode,m,s].predict(F[j],num_threads=1)
     sc[j,2,st,s]=quality+.30*(np.clip(ac[j,1],0,1)-rt)+.12*np.clip(ac[j,0],-2,8)+.25*(vi[j]-.5);sc[j,3,st,s]=g[:,0]+.3*(g[:,1]-rt*g[:,2])-.1*g[:,3];g=F@J[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];pol[:,0,st,s]=quality+.25*(np.clip(ap[:,1],0,1)-rt)+.10*np.clip(ap[:,0],-2,8)+.20*(vp-.5);pol[:,1,st,s]=g[:,0]+.25*(g[:,1]-rt*g[:,2])-.15*g[:,3]""",
    """     F=_packet[s,st]
     if len(j):
      Fj=_selected[st];g=Fj@H[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];sc[j,0,st,s]=quality
      sc[j,1,st,s]=_tree[st]
      sc[j,2,st,s]=quality+ac1+ac0+v0;sc[j,3,st,s]=g[:,0]+.3*(g[:,1]-rt*g[:,2])-.1*g[:,3]
      _stats['nonempty_economic_heads_retained']+=1;_stats['nonempty_tree_heads_retained']+=1
     else:_stats['empty_economic_products_avoided']+=1
     g=F@J[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];pol[:,0,st,s]=quality+ap1+ap0+vp0;pol[:,1,st,s]=g[:,0]+.25*(g[:,1]-rt*g[:,2])-.15*g[:,3];_stats['independent_policy_heads_retained']+=1""")
    ns=dict(original.__globals__,_packet_build=packet,_tree_packet=tree_packet,_stats=STATS)
    exec(compile(src,'<WU18 exact V16 schedule feature packet>','exec'),ns)
    fast=types.MethodType(ns['static'],owner)
    def static(*args,**kwargs):
        if kwargs or len(args)!=4 or not 1<=np.size(args[-1])//2<=64:
            STATS['original_layout_fallbacks']+=1
            return old(*args,**kwargs)
        # Same original frozen-domain adapter, including invalid-union check.
        result=fast(args[0],args[1],adapter(args[2]),args[3]) if adapter else fast(*args)
        STATS['static_calls']+=1
        if verify:
            exact(result,old(*args),'static packet');STATS['static_fields_exact']+=result.size
        return result
    owner.static=static

def install(ns,verify=False):
    install_one(ns['v16'],verify)
