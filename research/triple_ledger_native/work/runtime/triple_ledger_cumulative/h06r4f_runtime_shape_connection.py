"""Additive correction of scalar-to-vector transport at original 4F consumer.
Preserve parent receiver and original scanner, policy, labels and cash semantics.
"""
from types import MappingProxyType
from h06r4f_sequence_connection import SequenceReceiver as Parent,ro
class SequenceReceiver(Parent):
    def consume(self):
        result=super().consume()
        for key,p in tuple(self.lanes.items()):
            d=p['data'];n=len(p['times'])
            # Parent's read-only scalar records are contiguous length-one arrays.
            # Restore the original scan API's (N,) oracle and terminal arrays.
            assert d[4].size==d[5].size==n
            self.lanes[key]=MappingProxyType(dict(p,data=(*d[:4],ro(d[4].reshape(n)),ro(d[5].reshape(n)))))
        return result
