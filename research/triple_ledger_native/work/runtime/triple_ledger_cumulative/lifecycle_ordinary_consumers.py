"""Original lifecycle journals, delivered to separate causal recipient histories.
No policy authority, fitting or changes to source outcomes. Decision/forecast
references (including denied R03 offers) are not book-specific economic labels.
"""
from dataclasses import dataclass
from collections import Counter, defaultdict
import numpy as np
from v12_book_inputs import api,ptr,ro,P,I,L,BookInputs
from r99_r61_ordinary_consumers import LANES

@dataclass(frozen=True)
class JournalRecord:
    family:str
    index:int
    metadata:np.ndarray
    values:np.ndarray

@dataclass(frozen=True)
class Receipt:
    key:tuple
    native_lane:int
    native_identity:np.ndarray
    original_history:np.ndarray
    original_path:np.ndarray
    original_r1:np.ndarray
    source:JournalRecord
    recipient:object
    teacher:object

# Original journal layout: metadata width, value width, maturity coordinate.
SPECS={'HFT':('hg_hft_lifecycle',13,5,11),'PLERCI':('hg_plerci',12,60,9),
       'TRAIL':('hg_trail_received',24,128,7),'WATCHDOG':('hg_watchdog_received',18,8,5),
       'R03':('hg_r03_received',24,12,5)}

def activate(lib,h):
    """Call once, before first received quote of protected month >=2.
    Jan has an original cold-start policy with disabled HFT/PLERCI. Its
    unavailable journals must not be synthesized or silently activated.
    """
    if hasattr(lib,'hg_aovl_v6_enable_source_state_replay'):raise ValueError('ordinary pretraining build required')
    for fn in ('hg_hft_lifecycle_enable','hg_plerci_enable','hg_trail_received_enable','hg_watchdog_received_enable','hg_r03_received_enable'):
        if not api(lib,fn,[P])(h):raise RuntimeError(f'original lifecycle precondition failed: {fn}')

class LifecycleConsumers:
    def __init__(self,lib,h,q,f,s,book_inputs=None):
        self.lib,self.h,self.q,self.f,self.s=lib,h,q,f,s
        self.book=book_inputs
        self.count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);self.lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P])
        self.source={};self.histories={key:defaultdict(list) for key in LANES};self.source_menu={key:defaultdict(list) for key in LANES}
    def capture(self,cutoff,witness_limit=None):
        if not 0<cutoff<len(self.q):raise ValueError('invalid received frontier')
        h=self.h;lib=self.lib;f=self.f;s=self.s;all_stats={};byid={};apis={}
        for family,(prefix,mw,vw,ready) in SPECS.items():
            count=api(lib,prefix+'_count',[P]);read=api(lib,prefix+'_read',[P,I,L,P,P]);peer=api(lib,prefix+'_recipient',[P,I,I,I,I,I,I,L,P,P]);m=np.empty(mw,'i8');v=np.empty(vw,'f8');rows={};idx=defaultdict(list);early=0;kinds=Counter()
            for i in range(count(h)):
                if not read(h,i,cutoff,ptr(m),ptr(v)):continue
                mm,vv=ro(m),ro(v);assert 0<=mm[1]<len(f) and f[mm[1]]==mm[2] and s[mm[1]]==mm[3] and mm[2]<=mm[ready]<cutoff
                assert np.isfinite(vv).all()
                assert not read(h,i,int(mm[ready]),ptr(m),ptr(v));early+=1
                row=JournalRecord(family,i,mm,vv);rows[i]=row;idx[int(mm[1])].append(row);kinds[int(mm[0])]+=1
            self.source[family]=rows;byid[family]=idx;apis[family]=peer
            all_stats[family]=dict(source_total=count(h),mature=len(rows),kinds=dict(kinds),source_maturity_rejections=early,recipient_maturity_rejections=0,lanes={},book_bound_deliveries=0,source_only_deliveries=0)
        lm=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4')
        for key in LANES:
            for family in SPECS:all_stats[family]['lanes'][str(key)]=0
            for lane in range(self.count(h,*key)):
                args=(h,*key,lane)
                if not self.lane(*args,cutoff,ptr(lm),ptr(hist),ptr(path),ptr(r1)):continue
                ident,hist0,path0,r10=map(ro,(lm,hist,path,r1));book_packet=None;book_checked=False
                for family,(prefix,mw,vw,ready) in SPECS.items():
                    pm=np.empty(mw+14,'i8');pv=np.empty(vw,'f8');peer=apis[family];st=all_stats[family]
                    for row in byid[family].get(int(ident[0]),()):
                        if witness_limit is not None and st['lanes'][str(key)]>=witness_limit:break
                        assert peer(*args,row.index,cutoff,ptr(pm),ptr(pv)),(family,key,lane,row.index)
                        assert np.array_equal(pm[:mw],row.metadata) and np.array_equal(pm[mw:],ident) and np.array_equal(pv,row.values)
                        early=max(int(ident[5]),int(ident[10]),int(row.metadata[ready]));assert not peer(*args,row.index,early,ptr(pm),ptr(pv));st['recipient_maturity_rejections']+=1
                        # Shared lifecycle source record, independently paired with the
                        # strict recipient and teacher book outcomes when available.
                        # Missing/gapped actual or virtual outcomes stay absent.
                        if not book_checked:
                            book_packet=self.book.read(*key,lane,cutoff) if self.book is not None else None;book_checked=True
                        recipient,teacher=book_packet if book_packet is not None else (None,None)
                        receipt=Receipt(key,lane,ident,hist0,path0,r10,row,recipient,teacher)
                        self.histories[key][family].append(receipt);st['lanes'][str(key)]+=1
                        st['book_bound_deliveries' if recipient is not None else 'source_only_deliveries']+=1
                self._menus(key,lane,ident,cutoff,witness_limit)
        for family,st in all_stats.items():
            st['recipient_lanes_exercised']=sum(v>0 for v in st['lanes'].values());st['deliveries']=sum(st['lanes'].values())
        # Reference records without a matched book, including denied reservations,
        # stay separately available to all six recipients, never actual settlements.
        for family,rows in self.source.items():
            all_stats[family]['shared_reference_records']=len(rows)
        self.reference_histories={key: {family:tuple(rows.values()) for family,rows in self.source.items()} for key in LANES}
        menu_stats={str(k):{f:len(v) for f,v in x.items()} for k,x in self.source_menu.items()}
        return dict(families=all_stats,menu_lanes=menu_stats,menu_deliveries=sum(sum(v.values()) for v in menu_stats.values()),fit_called=False,authority_changed=False,witness_limit_per_family_lane=witness_limit)
    def _menus(self,key,lane,ident,c,witness_limit=None):
        h=self.h;lib=self.lib;args=(h,*key,lane);book,side=key[:2]
        # The existing native API enforces matching Actual side and strict
        # historical recipient/peer frontier for virtual side-specific menus.
        hft=api(lib,'hg_hft_menu_recipient',[P,I,I,I,I,I,I,I,L,P,P,P]);pl=api(lib,'hg_plerci_menu_recipient',[P,I,I,I,I,I,I,L,P,P]);m=np.empty(26,'i8');a=np.empty(71,'i4');v=np.empty(213,'f4')
        for family in (7,9):
            k=0
            while (witness_limit is None or len(self.source_menu[key][f'HFT{family}'])<witness_limit) and hft(*args,family,k,c,ptr(m),ptr(a),ptr(v)):
                assert m[4]<c and m[3]==side;assert np.array_equal(m[12:],ident)
                self.source_menu[key][f'HFT{family}'].append((lane,ro(m),ro(a),ro(v)));k+=1
        m=np.empty(20,'i8');v=np.empty(65,'f4');k=0
        while (witness_limit is None or len(self.source_menu[key]['PLERCI'])<witness_limit) and pl(*args,k,c,ptr(m),ptr(v)):
            assert m[3]<c and m[2]==side;assert np.array_equal(m[6:],ident)
            self.source_menu[key]['PLERCI'].append((lane,ro(m),ro(v)));k+=1

class NativeLifecycleBookInputs:
    """Strict lifecycle learner evidence from the native book, independent of
    V12 feature generation. Used by the focused original lifecycle replay."""
    def __init__(self,lib,h,f,s):
        self.h=h;self.f=f;self.s=s;self.native=api(lib,'hg_v5_parent_book',[P,I,I,I,I,L,P]);self.lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P])
        n=api(lib,'dl41_count',[P])(h);rows=np.empty((n,23),'i8');assert api(lib,'dl41_read',[P,P,I])(h,ptr(rows),n)
        lookup={(int(f[i]),int(s[i])):i for i in range(len(f))};self.ids={lookup[int(row[0]),int(row[2])]:k for k,row in enumerate(rows)};assert len(self.ids)==n
    def read(self,r,rs,t,ts,k,c):
        m=np.empty(14,'i8');h=np.empty(300,'f8');p=np.empty(24,'f8');x=np.empty(134,'f4')
        if not self.lane(self.h,r,rs,t,ts,k,c,ptr(m),ptr(h),ptr(p),ptr(x)):return None
        trade=self.ids[int(m[0])]
        def packet(b,s):
            a=np.empty(36,'i8')
            if not self.native(self.h,trade,b,s,0 if b==0 else 2,c,ptr(a)):return None
            assert a[0]==m[0] and a[1]==m[1] and a[4]==b and a[5]==s and a[8]<c and a[10]<c
            return ro(a)
        rec=packet(r,rs);teacher=packet(t,ts) if t>=0 else None
        return (rec,teacher) if rec is not None and (t<0 or teacher is not None) else None
