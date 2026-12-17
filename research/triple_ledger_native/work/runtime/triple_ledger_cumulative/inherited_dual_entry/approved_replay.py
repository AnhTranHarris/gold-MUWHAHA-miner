"""Approved V21 entry source for matched historical inheritance replay.

Use the sealed original nine-source input population, never its target labels
or stored R99 output. Run the original causal frozen model/router callbacks
on the received quote prefix. Native proposal-regeneration experiments are
separate and cannot silently replace the protected benchmark.
"""
from pathlib import Path
import ctypes as C
import json
import numpy as np
from .triple_handoff import digest
from .cooperative_entry import CooperativeEntry, VARIANTS, UNAVAILABLE

class ApprovedOfferSource:
    def __init__(self, root, month, q, fills, cbtype):
        self.month=int(month);self.q=q;root=Path(root)
        archive=root/'v16_archive_union_all_months.npz'
        corrected=root/'v16_archive_union_corrected_masks.npz'
        proof=json.loads((root/'v16_mask_recovery_receipt.json').read_text())
        if digest(archive)!=proof['legacy_archive_sha256'] or digest(corrected)!=proof['corrected_archive_sha256']:
            raise ValueError('approved offer source identity mismatch')
        f=np.asarray(fills,'i4');n=len(f)
        with np.load(archive,allow_pickle=False) as a,np.load(corrected,allow_pickle=False) as c:
            np.testing.assert_array_equal(a[f'f{month}'][:n],f)
            np.testing.assert_array_equal(c[f'f{month}'][:n],f)
            self.p=np.ascontiguousarray(a[f'p{month}'][:n],'i4');self.mask=np.ascontiguousarray(c[f'mask{month}'][:n],'i4')
            np.testing.assert_array_equal(c[f'p{month}'][:n],self.p)
            np.testing.assert_array_equal((self.mask&255).astype('u1').view('i1'),a[f'mask{month}'][:n])
        self.f=f.copy();self.index={int(x)-1:i for i,x in enumerate(f)};self.received=[];self.error=None
        self.cb=cbtype(self.receive)
    def receive(self,m,d,dt,mask,p):
        try:
            i=self.index.get(d)
            if i is None:return 0
            if m!=self.month or int(self.q['t'][d])!=dt or i!=len(self.received):raise ValueError('approved offer source frontier mismatch')
            np.ctypeslib.as_array(C.cast(mask,C.POINTER(C.c_int32)),shape=(2,))[:]=self.mask[i]
            np.ctypeslib.as_array(C.cast(p,C.POINTER(C.c_int32)),shape=(2,))[:]=self.p[i]
            self.received.append(d+1);return 1
        except Exception as e:self.error=repr(e);return -1
    def coverage(self,observer):
        observed=np.asarray(self.received,'i4');delivered=observer.frontiers[:,0];actual=np.asarray(delivered[delivered>=0]+1,'i4')
        np.testing.assert_array_equal(observed,self.f)
        np.testing.assert_array_equal(actual,self.f)
        if self.error:raise RuntimeError(self.error)
        return dict(source_domain='protected original nine-source offer inputs',scheduled=len(self.f),source_publications=len(observed),matched=len(actual),complete=True,native_regeneration_claim=False)

class ApprovedCooperativeEntry(CooperativeEntry):
    """Consume original frozen policy explicitly, with additive joint learning.

    When the new joint heads are not yet trained, retain the original native
    R99 decision, including the original R61 fallback. Do not replace an
    unavailable new joint forecast with arbitrary coefficients or a loss vote.
    """
    def __init__(self,n):
        super().__init__(n);self.protected_native=np.full(n,UNAVAILABLE,'i1')
    def __call__(self,port,h,k,d,t,state,parent,dual):
        proposal=super().__call__(port,h,k,d,t,state,parent,dual)
        if self.r99.last is None or self.r99.last[0]!=d:raise RuntimeError('missing frozen source at approved entry')
        row=self.r99.source.rows[-1]
        if (int(row['d']),int(row['dt']))!=(d,t):raise RuntimeError('stale frozen source')
        decision=int(row['original_policy_out'].reshape(2,16)[1,12])
        if decision!=dual:raise RuntimeError(f'protected native R99 decision mismatch at {d}: {decision} versus {dual}')
        self.protected_native[k]=decision;self.counts['protected_native_consumed']+=1
        selected=int(self.decisions[k,VARIANTS.index((1,'R99_unified'))])
        return decision if selected==UNAVAILABLE else proposal
