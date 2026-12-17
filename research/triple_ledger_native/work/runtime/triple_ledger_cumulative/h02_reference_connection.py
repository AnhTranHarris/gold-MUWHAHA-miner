"""Original H02 quote-pressure and probability-grid reference teachers.
The reference book is the frozen source's own simulated timer/policy book;
never relabel it as the Triple Ledger Actual. All three original schedules
and both original source variants retain their own previous-month table.
"""
from pathlib import Path
from dataclasses import dataclass
from collections import defaultdict
import ctypes as C,hashlib,importlib.util,json
import numpy as np
from v12_book_inputs import api,ptr,ro,P,I,L
from r99_r61_ordinary_consumers import LANES
W=Path(__file__).resolve().parent;D=W/'original_h02';F=W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128'
sp=importlib.util.spec_from_file_location('h02_entry_freeze_original',F/'load_entries.py');freeze=importlib.util.module_from_spec(sp);sp.loader.exec_module(freeze)
SCHEDULES=('R99 broad','R64 balanced','R61 broad')
VARIANTS={'grid':(5,5,8,'train','decisions'),'probability':(7,35,9,'prob_train','prob_decisions')}
CALL=C.CFUNCTYPE(None,C.POINTER(C.c_int32),C.POINTER(C.c_double),C.POINTER(C.c_int32),C.POINTER(C.c_double),C.POINTER(C.c_int32))

@dataclass(frozen=True)
class H02Record:
    month:int
    schedule:str
    variant:str
    identity:np.ndarray
    features:np.ndarray
    cells:np.ndarray
    forecast:np.ndarray
    actions:np.ndarray

class H02Reference:
    def __init__(self,raw,month):
        self.raw=Path(raw);self.month=int(month);assert 1<=self.month<=9
        self.q=np.memmap(self.raw,freeze.Q,'r')
        pins=json.loads((D/'source_receipt.json').read_text())
        expected=next(x['hash'] for x in pins if x.get('name','').endswith(f'month{self.month:02}.bin'))
        actual=hashlib.sha256(memoryview(self.q)).hexdigest();assert actual==expected
        self.quote_sha256=actual
    def replay(self,variant,schedule,cutoff,sink,selected_anchors=None):
        """Source-exact frozen inference, only quotes through exclusive cutoff.
        sink can spool records to disk. No new table fit, no model modification.
        Original H02's eligible j event has a j+1 quote witness; its reference
        observation is released only after that witness, never as a decision at j.
        """
        if not 1<cutoff<=len(self.q):raise ValueError('source quote frontier')
        cells,width,k,table_name,decision_name=VARIANTS[variant];lib=C.CDLL(str(W/f'h02_{variant}_teacher.so'));n=api(lib,'tablesize',[])()
        table=np.load(D/f'{table_name}_{self.month-1}.npz',allow_pickle=False)['table'] if self.month>1 else np.zeros(n,'f8')
        assert table.shape==(n,) and table.dtype==np.dtype('f8') and np.isfinite(table).all()
        original=freeze.load_entries(self.month,schedule);ix=int(np.searchsorted(original['fill_ordinal'],cutoff-1));f=np.ascontiguousarray(original['fill_ordinal'][:ix],'i4');s=np.ascontiguousarray(original['side'][:ix],'i1')
        q=self.q[:cutoff];req=np.empty((ix,k),'i2');meta=np.empty((ix,4),'i4');errors=[];events=0
        selected_anchors=None if selected_anchors is None else frozenset(map(int,selected_anchors));delivered=0
        @CALL
        def note(mp,xp,cp,yp,ap):
            nonlocal events,delivered
            if errors:return
            events+=1
            if selected_anchors is not None and mp[1] not in selected_anchors:return
            try:
                m,x,c,y,a=(ro(np.ctypeslib.as_array(p,shape=(n0,))) for p,n0 in ((mp,14),(xp,18),(cp,cells),(yp,width),(ap,k)))
                assert m[0]<ix and f[m[0]]==m[1] and s[m[0]]==m[2] and m[1]<m[3]<m[4]<cutoff
                assert np.isfinite(x).all() and np.isfinite(y).all() and np.isin(a,[0,1]).all()
                # Exact original pressure, trend and spread cells, not a renamed conventional RTS.
                assert m[11]==(0 if x[10]<-.25 else 2 if x[10]>.25 else 1)
                assert m[12]==(0 if x[5]*x[6]<0 else 1 if x[5]<0 else 2)
                assert m[13]==(m[11]*3+m[12])*2+int(q['a'][m[3]]-q['b'][m[3]]>x[9]*1.2)
                sink(H02Record(self.month,schedule,variant,m,x,c,y,a));delivered+=1
            except Exception as e:errors.append(e)
        fn=lib.observe_frozen;fn.argtypes=[P,I,P,P,I,P,P,P,CALL];fn.restype=None
        fn(ptr(q),cutoff,ptr(f),ptr(s),ix,ptr(table),ptr(req),ptr(meta),note)
        if errors:raise RuntimeError('original H02 observer failed') from errors[0]
        complete=q['t'][f]+30000<q['t'][-1]
        with np.load(D/f'{decision_name}_{self.month}.npz',allow_pickle=False) as z:expected=z[schedule][:ix];np.testing.assert_array_equal(req[complete],expected[complete])
        return dict(variant=variant,schedule=schedule,source_entries=ix,complete_entries=int(complete.sum()),archived_decision_checks=int(complete.sum())*k,event_records=events,delivered_records=delivered,selected_anchor_diagnostic=selected_anchors is not None,new_fit=False)

class H02Recipients:
    """One immutable source store, 30 independent recipient keys. Book labels
    are supplied by the strict native book interface, not H02 shadow results."""
    def __init__(self,ref,cutoff,records):
        self.month=ref.month;self.cutoff=cutoff;self.records=defaultdict(list)
        for row in records:
            if row.month!=self.month or row.identity[4]>=cutoff:raise ValueError('source maturity')
            self.records[int(row.identity[1]),int(row.identity[2])].append(row)
        self.records={k:tuple(v) for k,v in self.records.items()}
        self.histories={k:[] for k in LANES}
    def read(self,fill,source_side,frontier):
        if not 0<frontier<=self.cutoff:raise ValueError('frontier')
        return tuple(row for row in self.records.get((fill,source_side),()) if int(row.identity[4])<frontier)
    def connect(self,lib,h,book,cutoff,witness_limit=None):
        if cutoff>self.cutoff:raise ValueError('unreceived source frontier')
        count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);m=np.empty(14,'i8');hh=np.empty(300,'f8');p=np.empty(24,'f8');r1=np.empty(134,'f4');early=0
        for key in LANES:
            out=self.histories[key]
            for k in range(count(h,*key)):
                if not lane(h,*key,k,cutoff,ptr(m),ptr(hh),ptr(p),ptr(r1)):continue
                fill=int(m[1])
                if not any((fill,side) in self.records for side in (0,1)):continue
                packets=book.read(*key,k,cutoff)
                if packets is None:continue
                recipient,teacher=packets
                # Original frozen schedule only has its original selected side;
                # reference rows can be shared by side but never used as an opposite Actual label.
                for side in (0,1):
                    for row in self.read(fill,side,cutoff):
                        if witness_limit is not None and len(out)>=witness_limit:break
                        assert row.identity[1]==fill and row.identity[4]<cutoff
                        assert not any(x is row for x in self.read(fill,side,int(row.identity[4])));early+=1
                        out.append((k,ro(m),row,recipient,teacher))
                if witness_limit is not None and len(out)>=witness_limit:break
        return dict(source_records=sum(map(len,self.records.values())),source_anchors=len(self.records),recipient_lanes=sum(bool(v) for v in self.histories.values()),deliveries=sum(map(len,self.histories.values())),premature_reads_rejected=early,authority_changed=False,fit_called=False,witness_limit_per_lane=witness_limit)
