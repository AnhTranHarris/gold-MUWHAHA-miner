"""Engineering streaming maturity handoff. No order authority, no model fitting.
The report-only accumulator is NOT connected to any forecasting input.
"""
from collections import defaultdict,Counter
from bisect import bisect_left
import heapq,json
from types import SimpleNamespace
import ctypes as C
from .report_spool import EvidenceStore,DiskSequence
import numpy as np
from coinexx_r9.engine import ChronologicalEngine,NativeQuoteBlock
from lifecycle_ordinary_consumers import SPECS,LANES,api,ptr,ro,P,I,L,LifecycleConsumers,JournalRecord,Receipt
from ordinary_h04_connection import H04Recipients
from h06r4hi_native_frontier import NativeFrontier

class TimeBoundBlocks(ChronologicalEngine):
    """Exact chronological transport with an additional <=40s block span.
    The quote clock controls only observer delivery, never order decisions.
    """
    def native_blocks(self,tape,stop,chunk_size,*,seed=1):
        assert self.ticks_processed==0 and self._native_pending is None and seed==1 and 1<stop<=len(tape)
        q=tape[0];assert q['b']>0 and q['a']>=q['b']
        self.first_time_msc=self.last_time_msc=int(q['t']);self.ticks_processed=1
        times=tape['t'];start=seed;natural_end=seed;targets=()
        if __import__('os').getenv('TL_DOWNSTREAM_STATE')=='1':
            from .downstream_checkpoint import target_blocks
            targets=target_blocks()
        while start<stop:
            # Recovery may split native transport, but must never shift
            # the original observer schedule or publish an extra menu.
            if start==natural_end:
                natural_end=min(stop,start+chunk_size,int(np.searchsorted(times,int(times[start])+40000,'right')))
            end=min([natural_end]+[x for x in targets if start<x<natural_end]) if targets else natural_end
            self.wu31_observer_boundary=end==natural_end
            q=tape[start:end];t=q['t'];b=q['b'];a=q['a']
            assert len(q)>0 and np.all(t[1:]>=t[:-1]) and t[0]>=self.last_time_msc and np.all(b>0) and np.all(a>=b)
            block=NativeQuoteBlock(start,end,q);self._native_pending=block
            yield block
            assert self._native_pending is None
            start=end

class LiveBook:
    """A single received-frontier native packet owner, shared across research recipients."""
    def __init__(self,lib,h,ids,cutoff):
        self.h=h;self.cutoff=cutoff;self.cache={};self.lanes={};self.calls=0;self.reuses=0
        self.native=api(lib,'hg_v5_parent_book',[P,I,I,I,I,L,P]);self.lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P])
        n=api(lib,'hg_roll_count',[P])(h);first=api(lib,'hg_roll_first',[P])(h);assert n>=0 and first>=0
        a=np.empty((n,23),'i8');b=np.empty_like(a);assert api(lib,'hg_roll_read',[P,P,P,I])(h,ptr(a),ptr(b),n)
        assert np.array_equal(a[:,:13],b[:,:13])
        self.ids={}
        for k,row in enumerate(a):
            fill,side=int(row[0]),int(row[2]);i=bisect_left(ids,fill)
            assert i<len(ids) and ids[i]==fill
            self.ids[2*i+side]=first+k
        self.live_ids=set(self.ids)
    def read(self,r,rs,t,ts,k,c,identity=None):
        assert c==self.cutoff
        if identity is None:
            m=np.empty(14,'i8');h=np.empty(300,'f8');p=np.empty(24,'f8');x=np.empty(134,'f4')
            if not self.lane(self.h,r,rs,t,ts,k,c,ptr(m),ptr(h),ptr(p),ptr(x)):return None
        else:
            m=identity
        ident=int(m[0])
        if ident not in self.ids:return None
        trade=self.ids[ident]
        def packet(b,s):
            key=(trade,b,s)
            if key in self.cache:self.reuses+=1;return self.cache[key]
            a=np.empty(36,'i8');self.calls+=1
            if not self.native(self.h,trade,b,s,0 if b==0 else 2,c,ptr(a)):self.cache[key]=None;return None
            assert a[0]==ident and a[1]==m[1] and a[4]==b and a[5]==s and a[8]<c and a[10]<c
            self.cache[key]=ro(a);return self.cache[key]
        rec=packet(r,rs);teacher=packet(t,ts) if t>=0 else None
        return (rec,teacher) if rec is not None and (t<0 or teacher is not None) else None

class RollingResearch:
    """Retain immutable reporting deliveries only. All decisions remain native.
    Original H04 recipient transport operates on the live ledger; the report
    finalizer (no authority) reconstructs its complete independent evidence.
    """
    def __init__(self,lib,h,q,menus,early,*,spool_path=None):
        self.lib=lib;self.h=h;self.q=q;self.menus=menus
        self.store=EvidenceStore(spool_path) if spool_path is not None else None
        self.early=EarlyStream(early,self.store);early.capture=self.early.capture
        self.byfill=defaultdict(list) if self.store is None else None
        self.lane_archive=self.store.map("h04-lanes") if self.store is not None else None
        self.seen_lanes=set() if self.store is None else self.lane_archive;self.book_calls=0;self.book_reuse=0;self.windows=0;self.max_live=0
        self.receipts={key:defaultdict(dict) for key in LANES} if self.store is None else {key:{f:self.store.map(f"receipt:{key}:{f}") for f in SPECS} for key in LANES}
        self.source_menus={key:defaultdict(dict) for key in LANES} if self.store is None else {key:{f:self.store.map(f"menu:{key}:{f}") for f in ('HFT7','HFT9','PLERCI')} for key in LANES}
        self.source={family:({} if self.store is None else self.store.map(f"source:{family}")) for family in SPECS};self.pending={family:set() for family in SPECS}
        self.next={family:0 for family in SPECS};self.stats=Counter();self.live_deliveries=defaultdict(set);self.live_lanes=set();self.source_kinds={f:Counter() for f in SPECS};self.bound_deliveries=Counter();self.last_cut=-1
        self.active={family:{} for family in SPECS};self.expiry={family:[] for family in SPECS};self.menu_cursor={}
    def capture(self,end):
        cut=end-1
        if cut<=0 or cut==self.last_cut:return
        self.last_cut=cut;self.windows+=1
        lib,h=self.lib,self.h
        ids=self.menus.ids
        book=LiveBook(lib,h,ids,cut);self.max_live=max(self.max_live,len(book.ids))
        # Reference-only journal sources: pull each ready source exactly once;
        # unresolved native ordinals are revisited until strict maturity.
        byid={};apis={}
        for family,(prefix,mw,vw,ready) in SPECS.items():
            count=api(lib,prefix+'_count',[P])(h);read=api(lib,prefix+'_read',[P,I,L,P,P]);peer=api(lib,prefix+'_recipient',[P,I,I,I,I,I,I,L,P,P]);m=np.empty(mw,'i8');v=np.empty(vw,'f8')
            pending=self.pending[family];pending.update(range(self.next[family],count));self.next[family]=count
            for i in sorted(pending):
                if not read(h,i,cut,ptr(m),ptr(v)):continue
                mm,vv=ro(m),ro(v);assert 0<=mm[1]<2*len(ids) and ids[int(mm[1])//2]==mm[2] and int(mm[1])%2==mm[3] and mm[2]<=mm[ready]<cut and np.isfinite(vv).all()
                assert not read(h,i,int(mm[ready]),ptr(m),ptr(v))
                row=JournalRecord(family,i,mm,vv);self.source[family][i]=row;self.source_kinds[family][int(mm[0])]+=1;pending.remove(i)
                expires=int(self.q['t'][int(mm[2])])+120000
                if expires>=self.q['t'][cut]:
                    self.active[family][i]=row;heapq.heappush(self.expiry[family],(expires,i))
            heap=self.expiry[family];active=self.active[family]
            while heap and heap[0][0]<self.q['t'][cut]:
                _,i=heapq.heappop(heap);active.pop(i,None)
            idx=defaultdict(list)
            for row in active.values():idx[int(row.metadata[1])].append(row)
            byid[family]=idx;apis[family]=peer
        if not book.ids:
            if self.store is not None:self.store.commit(cut)
            return
        # Shared H03/H04 and lifecycle route delivery uses one immutable
        # lane packet per received frontier, not three repeated native reads.
        # Preserve the original H03 own/peer identity and maturity assertions.
        matured=defaultdict(list)
        c=LifecycleConsumers(lib,h,self.q,None,None,book)
        lm=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4')
        for key in LANES:
            for lane in range(c.count(h,*key)):
                args=(h,*key,lane)
                if not c.lane(*args,cut,ptr(lm),ptr(hist),ptr(path),ptr(r1)):continue
                ident,hist0,path0,r10=map(ro,(lm,hist,path,r1));anchor=int(ident[0])
                book_packet=book.read(*key,lane,cut,identity=ident);checked=True
                self.stats["shared_lane_reads_avoided"]+=2
                if book_packet is not None:
                    own,peer_packet=book_packet
                    assert tuple(own[4:6])==key[:2] and own[0]==ident[0] and own[1]==ident[1]
                    if key[2]>=0:assert peer_packet is not None and tuple(peer_packet[4:6])==key[2:] and peer_packet[0]==ident[0] and peer_packet[1]==ident[1]
                    ready=max(int(ident[5]),int(ident[10]),int(own[8]),int(own[10]),int(peer_packet[8]) if peer_packet is not None else -1,int(peer_packet[10]) if peer_packet is not None else -1)
                    assert ready<cut
                    matured[int(ident[1])].append((key,lane,ident,own,peer_packet,ready))
                self.early.receive(key,lane,anchor,cut);shared_receipt_digest=None
                for family,(prefix,mw,vw,ready) in SPECS.items():
                    dst=self.receipts[key][family];pm=np.empty(mw+14,'i8');pv=np.empty(vw,'f8');peer=apis[family]
                    for row in byid[family].get(anchor,()):
                        dk=(anchor,row.index)
                        seen=self.live_deliveries[anchor]
                        dkey=(key,family,row.index)
                        if dkey in seen:continue
                        # The live set is a bounded acceleration, disk unique keys
                        # still enforce identities if any erroneous expired row reappears.
                        if dk in dst:seen.add(dkey);continue
                        seen.add(dkey)
                        assert peer(*args,row.index,cut,ptr(pm),ptr(pv))
                        assert np.array_equal(pm[:mw],row.metadata) and np.array_equal(pm[mw:],ident) and np.array_equal(pv,row.values)
                        early=max(int(ident[5]),int(ident[10]),int(row.metadata[ready]))
                        assert not peer(*args,row.index,early,ptr(pm),ptr(pv))
                        if not checked:book_packet=book.read(*key,lane,cut);checked=True
                        recipient,teacher=book_packet if book_packet is not None else (None,None)
                        self.bound_deliveries[family]+=int(recipient is not None)
                        if self.store is None:dst[dk]=Receipt(key,lane,ident,hist0,path0,r10,row,recipient,teacher)
                        else:
                            if shared_receipt_digest is None:
                                shared_receipt_digest=self.store.lane_packet((key,lane,ident,hist0,path0,r10,recipient,teacher))
                            dst.receipt_ref(dk,shared_receipt_digest,row)
                # Only the next unread menu event is queried in each lane.
                # Stable anchor identity survives native lane compaction.
                hft=api(lib,'hg_hft_menu_recipient',[P,I,I,I,I,I,I,I,L,P,P,P]);pl=api(lib,'hg_plerci_menu_recipient',[P,I,I,I,I,I,I,L,P,P])
                mm=np.empty(26,'i8');aa=np.empty(71,'i4');vv=np.empty(213,'f4')
                for family in (7,9):
                    fam=f'HFT{family}';cursor=(key,anchor,fam);k=self.menu_cursor.get(cursor,0)
                    while hft(*args,family,k,cut,ptr(mm),ptr(aa),ptr(vv)):
                        assert mm[4]<cut and mm[3]==key[1] and np.array_equal(mm[12:],ident)
                        self.source_menus[key][fam][(anchor,int(mm[5]))]=(lane,ro(mm),ro(aa),ro(vv));k+=1
                    self.menu_cursor[cursor]=k
                mm=np.empty(20,'i8');vv=np.empty(65,'f4');cursor=(key,anchor,'PLERCI');k=self.menu_cursor.get(cursor,0)
                while pl(*args,k,cut,ptr(mm),ptr(vv)):
                    assert mm[3]<cut and mm[2]==key[1] and np.array_equal(mm[6:],ident)
                    self.source_menus[key]['PLERCI'][(anchor,int(mm[5]))]=(lane,ro(mm),ro(vv));k+=1
                self.menu_cursor[cursor]=k
        for rows in matured.values():
            for row in rows:
                key,lane,ident,own,peer_packet,ready=row;dk=(key,int(ident[0]))
                if dk not in self.live_lanes and dk not in self.seen_lanes:
                    self.live_lanes.add(dk)
                    if self.store is None:self.seen_lanes.add(dk);self.byfill[int(ident[1])].append(row)
                    else:self.lane_archive[dk]=row
        # Expire cursor keys, not the research receipt archive. No old quote,
        # model state or ledger history is read by a trading callback.
        self.menu_cursor={k:v for k,v in self.menu_cursor.items() if k[1] in book.live_ids}
        self.live_deliveries=defaultdict(set,{k:v for k,v in self.live_deliveries.items() if k in book.live_ids})
        self.live_lanes={k for k in self.live_lanes if k[1] in book.live_ids}
        self.early.expire(book.live_ids)
        self.book_calls+=book.calls;self.book_reuse+=book.reuses
        if self.store is not None:self.store.commit(cut)
    def report_rows(self):
        if self.store is not None:yield from self.lane_archive.values()
        else:
            for rows in self.byfill.values():yield from rows

    def lifecycle_receipt(self):
        all_stats={}
        for fam,rows in self.source.items():
            counts={str(k):len(v.get(fam,{})) for k,v in self.receipts.items()}
            bound=self.bound_deliveries[fam];total=sum(counts.values())
            all_stats[fam]=dict(source_total=self.next[fam],mature=len(rows),kinds=dict(self.source_kinds[fam]),source_maturity_rejections=len(rows),recipient_maturity_rejections=total,lanes=counts,book_bound_deliveries=bound,source_only_deliveries=total-bound,recipient_lanes_exercised=sum(v>0 for v in counts.values()),deliveries=total,shared_reference_records=len(rows))
        menu_stats={str(k):{f:len(v) for f,v in x.items() if len(v)} for k,x in self.source_menus.items()}
        return dict(families=all_stats,menu_lanes=menu_stats,menu_deliveries=sum(sum(v.values()) for v in menu_stats.values()),fit_called=False,authority_changed=False,witness_limit_per_family_lane=None,streaming=dict(windows=self.windows,max_live=self.max_live,native_book_calls=self.book_calls,shared_book_reuses=self.book_reuse,lane_packets=len(self.seen_lanes),pending_sources={k:len(v) for k,v in self.pending.items()},early_unique_events=len(self.early.records),early_shared_reuses=self.early.reused,**dict(self.stats)))
    def finish_spool(self,out):
        if self.store is None:raise ValueError("bounded report requires disk spool")
        (out/'matured_research_receipt.json').write_text(json.dumps(self.lifecycle_receipt(),indent=2))
        (out/'research_spool_receipt.json').write_text(json.dumps(self.store.finish(),indent=2))
    def checkpoint(self,out):
        # Research-only recovery checkpoint, emitted before terminal report.
        rows=list(self.report_rows())
        np.savez_compressed(out/'matured_lane_packets.npz',key=np.asarray([r[0] for r in rows],'i4').reshape(-1,4),lane=np.asarray([r[1] for r in rows],'i4'),identity=np.asarray([r[2] for r in rows],'i8').reshape(-1,14),own=np.asarray([r[3] for r in rows],'i8').reshape(-1,36),peer=np.asarray([r[4] if r[4] is not None else np.zeros(36,'i8') for r in rows],'i8').reshape(-1,36),peer_known=np.asarray([r[4] is not None for r in rows],bool),ready=np.asarray([r[5] for r in rows],'i8'))
        np.savez_compressed(out/'matured_early_packets.npz',**self.early.capture(self.last_cut))
        (out/'matured_research_receipt.json').write_text(json.dumps(self.lifecycle_receipt(),indent=2))
        if self.store is not None:
            (out/'research_spool_receipt.json').write_text(json.dumps(self.store.finish(),indent=2))
    def account_frontier(self,q,cutoff,execution):
        # Original NativeFrontier computation, using the report-only immutable
        # packets delivered at maturity. No old ledger is restored or queried.
        import h06r4hi_native_frontier as module
        original=module.H04Recipients
        def captured(*args,**kw):
            byfill=self.byfill
            if self.store is not None:
                byfill=defaultdict(list)
                for row in self.report_rows():byfill[int(row[2][1])].append(row)
            return SimpleNamespace(byfill=byfill,histories={key:[] for key in LANES})
        module.H04Recipients=captured
        try:return NativeFrontier(self.lib,self.h,None,q,cutoff,execution)
        finally:module.H04Recipients=original

def install_account():
    import inspect,textwrap
    from downstream import Downstream
    b=textwrap.dedent(inspect.getsource(Downstream.account_receipt))
    a="book=NativeLifecycleBookInputs(self.lib,self.h,f,s)\n    front=NativeFrontier(self.lib,self.h,book,self.q,cut,orders)"
    assert b.count(a)==1
    b=b.replace(a,"front=self.rolling_research.account_frontier(self.q,cut,orders)")
    g=dict(inspect.unwrap(Downstream.account_receipt).__globals__);exec(compile(b,'<report-only rolling account receiver>','exec'),g);Downstream.account_receipt=g['account_receipt']

class EarlyStream:
    """Original E07 strictly matured packet geometry and labels, one calculation
    per independent book/side/anchor/event. Research only, never exit authority.
    """
    def __init__(self,owner,store=None):
        self.o=owner;self.q=owner.q;self.records={} if store is None else store.map("early-records")
        self.lanes=defaultdict(list) if store is None else {key:DiskSequence(store.map(f"early-lane:{key}")) for key in LANES}
        self.cursor={};self.reused=0;self.live_records={}
        self.m=np.empty(27,'i8');self.x=np.empty(58,'f4');self.p=np.empty(8,'f4');self.y=np.empty(6,'f4');self.off=np.array([0,1],'i4')
    def receive(self,lane,i,anchor,cut):
        b,s,t,ts=lane;ep=0 if t<0 else 1;k=(lane,anchor);start=self.cursor.get(k,0);q=self.q
        m,x,p,y=self.m,self.x,self.p,self.y
        def cash(f,j,s):return int(q['b'][f])-int(q['a'][j])-2 if s else int(q['b'][j])-int(q['a'][f])-2
        j=start
        for j in range(start,32):
            if not self.o.read(self.o.h,*lane,i,ep,j,cut,ptr(m),ptr(x),ptr(p),ptr(y)):break
            ord_,f,id_,side,month,available,actual=map(int,m[:7]);book,sd,end,ready,net,valid=map(int,m[21:27])
            assert (book,sd)==((b,s) if t<0 else (t,ts)) and side==sd and month==self.o.month and f<ord_<end<=ready<cut
            assert cash(f,end,side)==net and np.isfinite(x).all() and int(x[16])==sd
            key=(book,sd,id_,ord_)
            if key not in self.live_records and key not in self.records:
                label=y.copy()
                if book!=0:
                    assert not valid and np.isnan(label).all()
                    if ord_+1<=end and q['t'][ord_+1]-q['t'][ord_]<=2000 and q['t'][ord_+1]-q['t'][f]<30000:
                        now=cash(f,ord_+1,side)/100.;value=net/100.
                        label[:4]=[now-value,min(now,0.)-min(value,0.),float(value>0),value]
                        ff=np.array([f],'i4');ss=np.array([side],'i1');ee=np.array([end],'i4');oo=np.array([ord_],'i4')
                        self.o.tail(ptr(q),end+1,ptr(ff),ptr(ss),ptr(ee),1,ptr(self.off),ptr(oo),ptr(label[4:]))
                        valid=1
                if valid and not np.isfinite(label).all():raise ValueError('invalid E07 target')
                record=(np.array([book,sd,id_,ord_,f,end,ready,net,valid,available,actual],dtype='i8'),x.copy(),p.copy(),label)
                self.records[key]=record;self.live_records[key]=record
            else:
                record=self.live_records.get(key)
                if record is None:record=self.records[key];self.live_records[key]=record
                assert tuple(record[0][:8])==(book,sd,id_,ord_,f,end,ready,net);self.reused+=1
            self.lanes[lane].append(key)
        else:j=32
        self.cursor[k]=j
    def expire(self,live):
        self.cursor={k:v for k,v in self.cursor.items() if k[1] in live}
        self.live_records={k:v for k,v in self.live_records.items() if k[2] in live}
    def capture(self,cut):
        import hashlib
        index={};out={};vals=[]
        # Canonicalize original lane-major, anchor-major order. Each native
        # event key is unique; original own/peer route identities separate.
        for lane in LANES:
            keys=sorted(self.lanes[lane],key=lambda k:(k[2],k[3]))
            ix=[]
            for key in keys:
                if key not in index:index[key]=len(vals);vals.append(self.records[key])
                ix.append(index[key])
            out['lane_'+'_'.join(map(str,lane))]=np.array(ix,'i8')
        assert len(index)==len(self.records)
        q=self.q
        out.update(meta=np.asarray([r[0] for r in vals],'i8').reshape(-1,11),x=np.asarray([r[1] for r in vals],'f4').reshape(-1,58),p=np.asarray([r[2] for r in vals],'f4').reshape(-1,8),y=np.asarray([r[3] for r in vals],'f4').reshape(-1,6),quote_rows=len(q),frontier=cut,month=self.o.month,frontier_ms=int(q['t'][cut]),quote_hash=hashlib.sha256(memoryview(q)).hexdigest())
        return out
