"""Exact streaming NPY parity for arbitrary and empty research receipt sets."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from qc_stream import SourceQCStream
with TemporaryDirectory() as t:
    root=Path(t)
    for n in (0,1,13286):
        rows=np.random.default_rng(74+n).normal(size=(n,18))
        s=SourceQCStream(root/'stream.npy')
        for row in rows:s.append(row)
        assert len(s)==n and s.selected==int(np.sum(rows[:,1]>=0))
        s.finish()
        np.save(root/'reference.npy',rows)
        assert (root/'stream.npy').read_bytes()==(root/'reference.npy').read_bytes()
        print(f'rows={n} exact_bytes=true')
