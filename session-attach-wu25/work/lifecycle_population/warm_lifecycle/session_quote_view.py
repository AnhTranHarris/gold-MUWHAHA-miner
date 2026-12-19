"""Explicit live observer quote-clock binding for an arbitrary attachment probe.

Frozen source archives, fitted weights and recipient policies are untouched.
This is not a full native state restore. Bind before the first event.
"""
import numpy as np

def _rebase_reference(source, q, offset):
    # Preserve row indices and all immutable archived model/trace arrays.
    # Translate ONLY the quote identity; comparisons still fail closed if
    # a fresh session differs from its uninterrupted historical reference.
    source.archive_z=source.z
    source.archive_q=source.q
    source.z=dict(source.z)
    f=source.z['f'].astype('i8')-offset
    if not np.all((f>=np.iinfo('i4').min)&(f<=np.iinfo('i4').max)):
        raise OverflowError('reference ordinal overflow')
    f=f.astype('i4');f.setflags(write=False)
    source.z['f']=f
    source.q=q
    if hasattr(source,'cutoff'):source.cutoff=len(q)

def bind_quote_observers(pipeline, q, offset, received=False):
    from h06r4b_event_connection import OBS_GRID, ptr, gaps
    if not pipeline.extended or len(q)<2 or not q.flags.c_contiguous:
        raise ValueError('invalid attachment quote view')
    if pipeline.b.events or pipeline.b.res or pipeline.e.events:
        raise RuntimeError('quote clock must be bound before observations')
    # Rebuild only the quote-pointer dependent grid, never the classifier.
    b=pipeline.b
    b.close()
    b.q=q
    b.cutoff=len(q)
    b.gap=gaps(q)
    b.e=OBS_GRID.make(ptr(q),len(q))
    if not b.e:
        raise RuntimeError('attachment observed grid creation failed')
    # The atlas and sequence observers consume the same session-local clock.
    e=pipeline.e
    e.q=q
    e.cutoff=len(q)
    e.gap=gaps(q)
    pipeline.f.q=q
    pipeline.f.cutoff=len(q)
    gap=gaps(q)
    # Live callbacks share a received prefix, while archive source objects
    # retain their pinned banks and their historical records.
    for observer in (pipeline.n,pipeline.u):
        observer.q=q
        observer.gap=gap
        observer.cutoff=len(q)
    economic=pipeline.r.source
    economic.q=q
    economic.gap=gap
    if not received:
        _rebase_reference(economic.race.trace,q,offset)
        _rebase_reference(pipeline.t.source,q,offset)
    return pipeline
