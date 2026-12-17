"""Additive entry handoff to inherited protected lifecycle.
Original native entry specialist owns the choice. The previously restored
Maximum Profit influence is applied inside adviser 4, without changing the
raw frozen predictions consumed by hold and exit.
"""
import numpy as np
from restore_entry import RestoredEntryBank

class LifecycleEntryBank(RestoredEntryBank):
    def receive(self,k,j,d,t,state,p):
        if not super().receive(k,j,d,t,state,p):
            return 0
        if self.month == 1:
            return 1
        frame=self.frames[k]
        v=frame['value']; valid=frame['valid']
        if valid[1,:,2].all():
            vp=v[1,:,2]
            for z in range(7):
                if valid[0,:,31+z].all():
                    weighted=v[0,:,31+z]+(self.weight-.20)*(vp-.5)
                    self.advice[k,z,4]=np.tanh(weighted[1]-weighted[0])
                    self.stats['frozen_profit_weighted_states']+=1
            self.stats['frozen_profit_supported_offers']+=1
        return 1

    def receipt(self,lib,h):
        r=super().receipt(lib,h)
        r.update(online_original_fit=bool(self.stats.get('r99_residual_calls',0)),
                 profit_weight=self.weight,unmodified_frozen_source_fields=True)
        return r
