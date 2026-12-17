"""Causally available original model families for forward operation.
The fold number is a model identifier. Archived boundaries describe historical
research eligibility, not actual publication dates. The latest eligible family
has no expiration. No fitting or timestamp translation is performed.
"""
from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from .triple_handoff import bind,digest,P,I,ptr
MIN_MS=-(1<<63)
W=Path(__file__).resolve().parents[1]
# Availability metadata for the authenticated original artifact family.
# No expiration or selection based on the incoming calendar month.
ARCHIVE_AVAILABILITY={1:MIN_MS,**{m:int(datetime(2026,m,1,tzinfo=timezone.utc).timestamp()*1000) for m in range(2,10)}}
@dataclass(frozen=True)
class SourceBundle:
    available_ms:int
    source_id:int
class ModelCatalog:
    def __init__(self,bundles):
        self.bundles=tuple(bundles)
        if not self.bundles or any(type(b.available_ms) is not int or type(b.source_id) is not int or not MIN_MS<=b.available_ms<(1<<63) or not 1<=b.source_id<=9 for b in self.bundles):
            raise ValueError('invalid original source bundle catalog')
        if any(b.available_ms<ARCHIVE_AVAILABILITY[b.source_id] for b in self.bundles):
            raise ValueError('source activation precedes authenticated research eligibility')
        if any(b.available_ms<=a.available_ms or b.source_id<=a.source_id for a,b in zip(self.bundles,self.bundles[1:])):
            raise ValueError('nonmonotonic source bundle availability')
        self._times=tuple(b.available_ms for b in self.bundles)
    @classmethod
    def approved_archive(cls):
        # Original prior-fold training / calibration, including the documented
        # embargo. Cold start has no fitted bank. Bundle 9 does not expire.
        return cls(SourceBundle(t,m) for m,t in ARCHIVE_AVAILABILITY.items())
    def select(self,t):
        i=bisect_right(self._times,int(t))-1
        if i<0:raise ValueError('no causally available original source bundle')
        return self.bundles[i]
    def load_advisers(self,b):
        weights=[];hashes=[]
        if b.source_id>1:
            paths=[W/f'original_v16/policy_heads_1_{b.source_id}.npz',W/f'original_v12/heads_1_{b.source_id}.npz']
            for path in paths:
                expected={name:sha for sha,name in (line.split(maxsplit=1) for line in (path.parent/'SHA256SUMS').read_text().splitlines())}[path.name]
                actual=digest(path)
                if actual!=expected:raise ValueError('frozen original model hash mismatch')
                hashes.append(actual)
                with np.load(path,allow_pickle=False) as z:weights.append(dict(z))
        return weights,hashes
    def bind_native(self,lib,h):
        times=np.asarray(self._times,'i8');ids=np.asarray([b.source_id for b in self.bundles],'i4')
        if bind(lib,'hg3_native_source_catalog_bind',[P,I,P,P])(h,len(ids),ptr(times),ptr(ids))!=1:
            raise RuntimeError('native source catalog binding failed')
    def receipt(self):
        return [dict(source_id=b.source_id,available_ms=b.available_ms) for b in self.bundles]
