"""Read-only recipient-specific original native entry publications.
No scoring, fitting, outcome inversion or replacement of the original source.
Every read uses the current pre-fill frontier and original native maturity masks.
"""
from dataclasses import dataclass
import numpy as np
from .triple_handoff import bind, ptr, P, I, L

# Exact ABI widths from aovl_native.hpp and v13–21_received.hpp.
DIRECT = {
    'r34': (('r3','f4',6),('r4','f4',8),('selection','i4',5)),
    'r5': (('values','f4',224),), 'r5b': (('values','f4',383),),
    'r5cde': (('values','f4',146),), 'v4': (('values','f4',329),),
    'v5': (('values','f8',492),), 'local': (('values','f8',129),),
    'v6': (('values','f8',524),), 'v7': (('values','f8',410),),
    'v8': (('values','f8',520),), 'v9': (('values','f8',1020),),
    'v10': (('values','f8',1258),), 'v11': (('values','f8',1219),),
    'v12': (('clock','i8',5),('values','f8',631),('policy','i4',28),('targets','i4',15)),
}
# Fill and settlement publications use the original native availability rules.
DIRECT.update({
    'v6_final': (('policy','f4',64),), 'v7_final': (('policy','f4',96),),
    'v8_final': (('policy','f4',96),), 'v9_final': (('policy','i4',18),),
    'v10_final': (('policy','i4',34),), 'v11_final': (('policy','i4',18),),
    'v8_stress': (('clock','i8',6),('targets','i4',9)),
    'v9_path': (('clock','i8',1),('targets','i4',8)),
    'v10_path': (('clock','i8',1),('targets','i4',12)),
    'v11_event_frame': (('clock','i8',3),('values','f4',64),('offer','i4',14),('final','i4',14)),
})
LATER = {
    'v13': (7,264,22,3,8,44), 'v14': (7,417,16,3,4,40),
    'v15': (8,887,30,3,4,72), 'v16': (8,790,32,5,2,22),
    'v17': (8,1340,34,3,2,12),
    'v18': (6,654,46,24,3,2), 'v19': (9,854,48,5,2,0),
    'v20': (9,696,40,17,2,0), 'v21': (9,593,38,60,2,0),
}

def later_schema(name):
    m,x,o,y,p,t=LATER[name]
    common=(('clock','i8',m),('values','f8',x))
    if name in ('v19','v20','v21'):
        return common+(('offer_admission','i4',2*o),('priority','f4',o),('targets','i4' if name=='v19' else 'f4',y),('parent','i4',p))
    return common+(('policy','i4',o),('targets','f4' if name=='v18' else 'i4',y),('neighbor_or_parent','i4',p),('auxiliary','i4' if name=='v18' else 'f8',t))

@dataclass(frozen=True)
class Recipient:
    port: object
    book: int
    side: int
    frontier: tuple

    def _read(self, name, prefix, types, schema):
        if self.port._current()!=self.frontier:
            raise RuntimeError('recipient view expired')
        arrays={key:np.empty(width,dtype) for key,dtype,width in schema}
        fn=bind(self.port.lib,name,[P,*types,*([P]*len(arrays))])
        if fn(self.port.h,*prefix,*map(ptr,arrays.values()))!=1:
            return None
        for a in arrays.values():a.setflags(write=False)
        return arrays

    def decision(self, family):
        """Current offer only; V12 has its own native availability clock."""
        k,d=self.frontier;r,s=self.book,self.side
        if family=='v1_r1':
            return self._read('hg_aovl_decision_read',(r,s,k,d),[I,I,I,L],(('clock','i8',5),('history','f8',300),('r1','f4',134)))
        if family=='r2':
            return self._read('hg_aovl_r2_read',(k,d),[I,L],(('values','f4',234),))
        if family not in DIRECT:raise ValueError('unknown offer family')
        return self._read('hg_aovl_'+family+'_decision',(r,s,k,d),[I,I,I,L],DIRECT[family])

    def history_count(self, teacher=-1, teacher_side=0, family='v1_r1'):
        if self.port._current()!=self.frontier:raise RuntimeError('recipient view expired')
        self._teacher(teacher,teacher_side, family in LATER)
        name='hg_aovl_'+(family+'_count' if family in LATER or family in ('v11_event','observed') else 'lane_count')
        return bind(self.port.lib,name,[P,I,I,I,I])(self.port.h,self.book,self.side,teacher,teacher_side)

    def _teacher(self,t,ts,source=False):
        if t not in ((-2,-1,0,1,2) if source else (-1,0,1,2)) or t==self.book or ts not in (0,1):raise ValueError('invalid teacher lane')

    def history(self, family, index, teacher=-1, teacher_side=0):
        """Original independent source clock (-2), own matured (-1), peer (0–2)."""
        self._teacher(teacher,teacher_side,family in LATER)
        if not isinstance(index,int) or index<0:raise ValueError('explicit nonnegative source index required')
        _,d=self.frontier;r,s=self.book,self.side;args=(r,s,teacher,teacher_side,index,d);types=[I,I,I,I,I,L]
        if family in LATER:return self._read('hg_aovl_'+family+'_read',args,types,later_schema(family))
        if family=='r99':return self._read('hg_aovl_r99_evidence',args,types,(('clock','i8',13),('basis','f4',239),('targets','f4',2),('peer','f4',2)))
        if family=='r61':return self._read('hg_aovl_r61_evidence',args,types,(('clock','i8',13),('basis','f4',161),('worst','i4',2)))
        if family=='ln':return self._read('hg3_ln_recipient_evidence',args,types,(('clock','i8',18),('geometry','f4',1208),('predictions','f8',26)))
        if family=='range05_geometry':return self._read('hg_range05_recipient',args,types,(('clock','i8',15),('geometry','f4',142)))
        if family=='v11_event':return self._read('hg_aovl_v11_event_read',args,types,(('clock','i8',6),('values','f8',131),('targets','i4',2),('offer','i4',14),('final','i4',14)))
        if family=='observed':return self._read('hg_aovl_observed_read',args,types,(('clock','i8',16),('basis','f4',166),('raw','f4',12),('targets','f4',13),('columns','i4',13)))
        if family=='v12_targets':return self._read('hg_aovl_v12_lane_targets',args,types,(('targets','f8',46),))
        if family=='v1_r1':return self._read('hg_aovl_lane_read',args,types,(('clock','i8',14),('history','f8',300),('path','f8',24),('r1','f4',134)))
        if family not in DIRECT:raise ValueError('unknown historical family')
        schema=DIRECT[family]
        if family=='r34':schema+=(('cash','f4',4),('exit','i4',4))
        return self._read('hg_aovl_'+family+'_lane',args,types,schema)

    def transition(self, clock, index=None, teacher=-1, teacher_side=0):
        if clock not in (0,1,2):raise ValueError('original transition clock 0–2 required')
        k,d=self.frontier;r,s=self.book,self.side
        schema=(('clock','i8',6),('values','f8',163),('targets','i4',12))
        if index is None:return self._read('hg_aovl_transition_decision',(r,s,k,clock,d),[I,I,I,I,L],schema)
        self._teacher(teacher,teacher_side)
        if not isinstance(index,int) or index<0:raise ValueError('invalid source index')
        return self._read('hg_aovl_transition_lane',(r,s,teacher,teacher_side,index,clock,d),[I,I,I,I,I,I,L],schema)

    def path(self, horizon, index, teacher=-1, teacher_side=0):
        self._teacher(teacher,teacher_side)
        if horizon not in (15,30) or not isinstance(index,int) or index<0:raise ValueError('invalid path clock or index')
        _,d=self.frontier
        return self._read('hg_aovl_v4_lane_path',(self.book,self.side,teacher,teacher_side,index,horizon,d),[I,I,I,I,I,I,L],(('targets','i4',12),))
