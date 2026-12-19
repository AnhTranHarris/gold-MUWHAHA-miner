"""Typed received-session input, separate from archived model identity."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class ReceivedQuoteInput:
    quotes: np.ndarray
    source_id: int

    def __post_init__(self):
        q=self.quotes
        if q.dtype != np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]) or q.ndim!=1 or len(q)<2 or not q.flags.c_contiguous:
            raise ValueError('invalid received quote representation')
        if q.flags.writeable:
            raise ValueError('received replay input must be read-only')
        if not 1<=self.source_id<=9:
            raise ValueError('unknown frozen source bundle')
        if np.any(np.diff(q['t'])<0) or np.any(q['a']<q['b']):
            raise ValueError('invalid received chronological quote stream')

    def view(self,source_id,cutoff=None):
        if source_id!=self.source_id:raise ValueError('received model bundle mismatch')
        if cutoff is not None and not 1<cutoff<=len(self.quotes):raise ValueError('invalid received frontier')
        return self.quotes if cutoff is None else self.quotes[:cutoff]

def verify_model_assets(directory,month,names):
    """Verify precisely the immutable inference assets, not old trades/reports."""
    import hashlib,json
    from pathlib import Path
    p=Path(directory)
    manifest=json.loads((p/f'complete_{month}.json').read_text())
    pins=manifest.get('files',manifest)
    for name in names:
        if name not in pins:raise ValueError('missing frozen model provenance: '+name)
        with (p/name).open('rb') as f:
            digest=hashlib.file_digest(f,'sha256').hexdigest()
        if digest!=pins[name]:raise ValueError('frozen inference asset mismatch: '+name)
