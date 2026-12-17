"""Independent native 4D state contracts. Frozen archive never becomes native state."""
from dataclasses import dataclass
from types import MappingProxyType
import numpy as np
from h06r4b_native_folds import Identity,full_frontier,lane_teacher
from h06r4n_event_connection import LANES
from h06r4d_source import E,F,H,L,K,MODES,ROLES
GATES=tuple(m+'_'+r for m in MODES for r in ROLES)
@dataclass(frozen=True)
class SurfaceState:
    identity:Identity
    banks:object
    gates:object

def validate_state(st,month):
    if not isinstance(st,SurfaceState):raise ValueError('4D typed native state required')
    i=st.identity
    if i.teacher!=lane_teacher(i.lane,i.origin) or i.decision_month!=month or i.prior_month!=month-1:raise ValueError('4D state identity/chronology')
    if set(st.banks) not in (set(),set(MODES)) or set(st.gates)!=set(GATES):raise ValueError('4D state schema')
    if any(v not in (0,10,25,50,100,1e9) for v in st.gates.values()):raise ValueError('4D gate schema')
    if not st.banks and any(v<1e8 for v in st.gates.values()):raise ValueError('4D no-model gate must remain disabled')
    if st.banks:
        if i.prior_month<1 or i.frontier!=full_frontier(i.prior_month):raise ValueError('4D complete earlier native month required')
        for m,(surface,early) in st.banks.items():
            dim=E['basis'](np.zeros((1,F),'f4'),m).shape[1]
            if surface.shape!=(6,dim,H,L,K) or early.shape!=(6,dim,L):raise ValueError('4D bank shape')
            if any(a.flags.writeable or not np.isfinite(a).all() for a in (surface,early)):raise ValueError('4D immutable finite bank required')
            opposite=3*(1-i.teacher[1]);assert not np.any(surface[opposite:opposite+3]),'4D opposite-side fitted state'
    return i.lane,i.origin

def untrained_surface_states(month):
    for lane in LANES:
        for origin in ('own','peer'):
            if origin=='peer' and lane[2]<0:continue
            yield SurfaceState(Identity(lane,origin,lane_teacher(lane,origin),month,month-1,0),MappingProxyType({}),MappingProxyType({k:1e9 for k in GATES}))
