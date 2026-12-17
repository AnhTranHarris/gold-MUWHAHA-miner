"""Separate true nine-source provenance from historical V16 frozen-head input.
The signed int8 representation was used in the pinned original prepare.py.
Only the original frozen source functions receive that representation; never
use it to reconstruct membership or as a new model's source-domain prior.
No fitting or authority change.
"""
import numpy as np
from v16_source import OriginalV16

def validated_mask(mask):
    a=np.asarray(mask)
    if a.dtype.kind not in 'iu' or a.ndim not in (1,2) or a.shape[-1]!=2 or np.any((a<0)|(a>511)):
        raise ValueError('V16 invalid native nine-source membership')
    if np.any(np.bitwise_or(a[...,0],a[...,1])==0):
        raise ValueError('V16 empty native union')
    return np.ascontiguousarray(a,dtype='i4')

def original_frozen_mask(mask):
    a=validated_mask(mask)
    return np.ascontiguousarray((a & 255).astype('u1').view('i1'),dtype='i4')

class FrozenV16Domain(OriginalV16):
    """Preserve original frozen scoring and branch policy using the exact
    historical encoding. Correct provenance stays in native Record.mask.
    The corrected basis is separately available for future approved research;
    recovered historical Gram matrices MUST NOT be applied to that basis.
    """
    def static(self,m,x,mask,p):
        return super().static(m,x,original_frozen_mask(mask),p)
    def policy(self,m,d,dt,t,mask,p,x):
        return super().policy(m,d,dt,t,original_frozen_mask(mask),p,x)
    def corrected_basis(self,x,mask,side):
        if side not in (0,1):raise ValueError('invalid specialist side')
        a={'x':np.asarray(x,'f4').reshape(-1,140),'mask':validated_mask(mask).reshape(-1,2)}
        return self.r['basis'](a,side)
