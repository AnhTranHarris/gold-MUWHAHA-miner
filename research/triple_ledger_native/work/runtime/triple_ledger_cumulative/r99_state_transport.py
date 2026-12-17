"""R99 additive pre-training carry transport.

Retain original two-schedule V16 policy/reservation/teacher journal alongside
native Actual/Profit/Loss settlement rows. No fitting, residual execution,
calibration selection, threshold changes or order authority in this module.
The original chronological monthly reset of policy capacity is unchanged;
preceding months supply historical evidence, not stale reservations.
"""
from pathlib import Path
from functools import lru_cache
from types import MappingProxyType
import json, os, tempfile
import numpy as np
from r99_book_connection import immutable
from r99_gram_connection import digest
from r99_month_carry import QT, PINS, NATIVE, complete_native_month
from r99_chronological_assembly import CarryStore, NativeCalibration

FORMAT = 'r99-native-carry-v2'
# Original V16 callback source state, not substitute model values.
ROW_FIELDS = ('d','dt','t','p','mask','raw_mask','x','branch',
              'original_policy_out','pre','y','mature')


def policy_state(rows):
    """Serialize the actual received source rows without reconstructing policy."""
    rows = tuple(rows)
    if not rows or any(not set(ROW_FIELDS).issubset(r) for r in rows):
        raise ValueError('complete original callback policy/state journal required')
    n = len(rows)
    policy = np.ascontiguousarray([r['original_policy_out'] for r in rows], 'i4')
    pre = np.ascontiguousarray([r['pre'] for r in rows], 'i8')
    y = np.ascontiguousarray([r['y'] for r in rows], 'i4')
    mature = np.ascontiguousarray([r['mature'] for r in rows], '?')
    if (policy.shape != (n,32) or not np.isin(policy,[-1,0,1]).all()
            or pre.shape != (n,2,2,3) or y.shape != (n,5)
            or mature.shape != (n,)):
        raise ValueError('invalid original V16 callback state geometry')
    return dict(original_policy_out=policy, pre=pre, y=y, mature=mature)


def _payload(c):
    """One complete transport: original callback fields plus exact book identities."""
    state = policy_state(c.rows)
    for name in ROW_FIELDS[:8]:
        a = np.asarray([r[name] for r in c.rows]); b = np.asarray(getattr(c,name))
        if a.shape != b.shape or not np.array_equal(a,b):
            raise ValueError(f'callback and connection mismatch: {name}')
    records = np.asarray([[*map(int,r['identity']), int(r['fill']),
                           int(r['exit']),int(r['ready']),int(r['cash'])]
                          for r in c.original_native_records],'i8').reshape(-1,7)
    return dict(**{k:np.asarray(getattr(c,k)) for k in ROW_FIELDS[:8]},
                **state, thresholds=c.thresholds, fallback=c.fallback,
                records=records)


def _restore_rows(z):
    if any(k not in z for k in ROW_FIELDS):
        raise ValueError('incomplete callback state archive')
    # NPZ entries must be decompressed only once, not for every offer.
    a={k:immutable(z[k]) for k in ROW_FIELDS}
    n=len(a['d'])
    if any(len(v)!=n for v in a.values()):
        raise ValueError('incomplete callback state archive')
    rows=[]
    for i in range(n):
        row={k:a[k][i] for k in ROW_FIELDS if k not in ('d','dt','t','mature')}
        row.update(d=int(a['d'][i]),dt=int(a['dt'][i]),t=int(a['t'][i]),mature=bool(a['mature'][i]))
        rows.append(row)
    policy_state(rows)
    return rows


def corrected_parent(c, mode):
    """Exact R93_94_both original policy output; no predicted-side fabrication."""
    if mode not in (0,1): raise ValueError('invalid R99 schedule')
    return immutable(policy_state(c.rows)['original_policy_out'].reshape(-1,2,16)[:,mode,2],'i1')


class FullStateCarryStore(CarryStore):
    """Authenticated full-native-month carries; old format remains untouched.

    Commit only after the inherited protected execution and exact ordinary
    callback population have both finished. Restore the same operational
    book class with all original state, not the earlier reduced row schema.
    """
    def _paths(self,m):
        a=self.directory/f'r99_full_state_m{m:02}.npz'
        return a,a.with_suffix('.json')

    def _forward_paths(self,m):
        a=self.directory/f'r99_native_forward_m{m:02}.sqlite'
        return a,a.with_suffix('.json')

    def forward_writer(self,m,external_sink=None):
        return NativeForwardWriter(self,m,external_sink)

    def forward_evidence(self,m):
        return NativeForwardEvidence(self,m)

    def commit(self,c,source_tape,*,frontier,offer_count,record_count,
               execution_finished,execution_parity):
        if not (execution_finished and execution_parity and frontier==len(c.q)-1
                and offer_count==len(c.d) and record_count==len(c.original_native_records)
                and complete_native_month(c,source_tape)):
            raise ValueError('completed pinned ordinary native month required; prefix/reference cannot be committed')
        payload=_payload(c); a,b=self._paths(c.month)
        if a.exists() or b.exists():
            if not (a.exists() and b.exists()):raise ValueError('incomplete existing carry; preserved')
            old=self.read.__wrapped__(self,c.month); old_payload=_payload(old)
            if any(not np.array_equal(payload[k],old_payload[k],equal_nan=True) for k in payload):
                raise ValueError('conflicting native carry; existing evidence retained')
            return json.loads(b.read_text())
        a.parent.mkdir(parents=True,exist_ok=True)
        # Exclusive publication; an existing checkpoint is never replaced.
        fd, name=tempfile.mkstemp(dir=a.parent,prefix='.r99_native_',suffix='.npz'); os.close(fd)
        tmp=Path(name); jt=tmp.with_suffix('.json')
        try:
            with tmp.open('wb') as f:
                np.savez_compressed(f,format=FORMAT,month=c.month,domain=NATIVE,
                                    quote_hash=PINS[f'month{c.month:02}.bin'],**payload)
            receipt=dict(format=FORMAT,month=c.month,sha256=digest(tmp),path=str(a),
                         quotes=len(c.q),offers=len(c.d),native_records=len(c.original_native_records),
                         frontier=int(frontier),execution_finished=True,execution_parity=True,
                         domain=NATIVE,quote_hash=PINS[f'month{c.month:02}.bin'],
                         preserved_source_fields=list(ROW_FIELDS),fit_called=False,authority_changed=False)
            jt.write_text(json.dumps(receipt,indent=2)+'\n')
            os.link(tmp,a);os.link(jt,b)
            return receipt
        finally:
            tmp.unlink(missing_ok=True);jt.unlink(missing_ok=True)

    @lru_cache(maxsize=3)
    def read(self,m):
        from r99_operational_port import OperationalR99BookConnection
        a,b=self._paths(m);r=json.loads(b.read_text());p=self.raw/f'month{m:02}.bin'
        if (r['format']!=FORMAT or r['month']!=m or r['domain']!=NATIVE
            or not r['execution_finished'] or not r['execution_parity']
            or r['frontier']!=r['quotes']-1 or r['quote_hash']!=PINS[p.name]
            or r['fit_called'] or r['authority_changed'] or digest(a)!=r['sha256']
            or digest(p)!=PINS[p.name]):raise ValueError('unqualified native carry receipt/source')
        q=np.memmap(p,QT,'r')
        with np.load(a,allow_pickle=False) as z:
            if str(z['format'])!=FORMAT or int(z['month'])!=m or str(z['domain'])!=NATIVE or str(z['quote_hash'])!=PINS[p.name]:
                raise ValueError('foreign carry identity')
            rows=_restore_rows(z)
            rec=[dict(identity=(int(t),int(b),int(s)),fill=int(f),exit=int(e),ready=int(rd),cash=int(c))
                 for t,b,s,f,e,rd,c in z['records']]
            c=OperationalR99BookConnection(q,m,rows,z['thresholds'],z['fallback'],rec,
                                            complete_offer_journal=True,source_domain=NATIVE)
        if (not complete_native_month(c,p) or (len(q),len(rows),len(rec))!=(r['quotes'],r['offers'],r['native_records'])):
            raise ValueError('native full carry population mismatch')
        c.complete_native_month=True
        return c


class FullStateCalibration(NativeCalibration):
    """Re-use the original five calibration callables and exact stored parent.
    No threshold search until separately authorized training/selection.
    """
    def bind_received(self,mode,score_tape,*,decision_first_ms):
        return super().bind(mode,score_tape,corrected_parent(self.c,mode),
                            decision_first_ms=decision_first_ms)


def preceding_calibration(store, month, mode, score_tape, decision_first_ms):
    """Connect preceding authenticated native month to the next month's router.
    Requires independent earlier-trained forward score tape; no invented bank.
    Returns the five exact callable/argument pairs, never invokes choose().
    """
    if month<=2: return MappingProxyType({}) # original calibration cold start
    if score_tape is None:
        with store.forward_evidence(month-1) as evidence:
            score_tape=evidence.calibration(mode)
    if int(score_tape['month'])!=month-1:raise ValueError('wrong preceding calibration month')
    return FullStateCalibration(store.read(month-1)).bind_received(
        mode,score_tape,decision_first_ms=decision_first_ms)

# Persist the actual independently authorized source publications once. The
# original reciprocal fit and preceding-month calibration read those same
# received forecasts; they no longer depend on an external caller inventing
# a matching population or recomputing predictions after the fact.
# No database is created in the connection-only driver.
import sqlite3, zlib
from r99_book_connection import ORIGINS, SIDES, Publication
from v16_source import CONFIG
FORWARD_FORMAT='r99-native-forward-v1'
FORWARD_DTYPE=np.dtype([('values','<f8',(2,7,len(ORIGINS),7)),
                        ('trained','<i8',(2,7,len(ORIGINS))),
                        ('joint','<f8',(2,7,len(SIDES),4)),
                        ('scores','<f8',(2,7,2,2)),
                        ('joint_trained','<i8',(2,7)),
                        ('joint_present','u1',(2,7)),
                        ('routes','i1',(2,len(CONFIG)))])
ORIGIN_INDEX={o:i for i,o in enumerate(ORIGINS)}
ORIGIN_WIDTH=tuple(6 if (o[0][0] if o[1]=='own' else o[0][2])==0 else 7 for o in ORIGINS)

class NativeForwardWriter:
    """One received native offer per row, all 14 schedule/state surfaces.

    SQLite is only the lossless evidence store. No model, label, weight,
    threshold or selection is generated by storage. A prefix or interrupted
    run never becomes a preceding-month fit/calibration source.
    """
    def __init__(self,store,month,external_sink=None):
        self.store=store;self.month=int(month);self.external_sink=external_sink
        store.directory.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=store.directory,prefix='.r99_forward_',suffix='.sqlite');os.close(fd)
        self.temp=Path(name);self.db=sqlite3.connect(self.temp);self.count=0;self.last_d=-1;self.last_dt=-1;self.closed=False
        self.db.execute('CREATE TABLE offers (i INTEGER PRIMARY KEY, d INTEGER NOT NULL UNIQUE, dt INTEGER NOT NULL, evidence BLOB NOT NULL)')

    def __call__(self,month,d,i,now,candidates,publications):
        if self.closed or month!=self.month or i!=self.count or d<=self.last_d or now<self.last_dt:raise ValueError('nonchronological R99 forward publication')
        if set(publications)!={(m,s) for m in (0,1) for s in range(7)}:raise ValueError('complete original reservation-state publication required')
        a=np.zeros(1,FORWARD_DTYPE);a['values'].fill(np.nan);a['joint'].fill(np.nan);a['scores'].fill(np.nan);a['joint_trained'].fill(-1);a['routes'].fill(-2)
        for (mode,state),entry in publications.items():
            if (entry['month'],entry['decision_index'],entry['decision_ms'],entry['mode'],entry['state'])!=(month,i,now,mode,state):raise ValueError('foreign publication surface')
            pub=entry['origin_forecasts']
            if set(pub)!=set(ORIGINS):raise ValueError('all 54 independent source publications required')
            for k,o in enumerate(ORIGINS):
                v=pub[o];width=ORIGIN_WIDTH[k]
                if not isinstance(v,Publication) or (v.mode,v.origin,v.decision_index,v.decision_ms,v.state)!=(mode,o,i,now,state) or v.trained_before_ms>=now:raise ValueError('foreign or in-fit source publication')
                roles=('direct','economic') if width==6 else ('direct','economic','orientation')
                if set(v.values)!=set(roles):raise ValueError('incomplete source publication heads')
                x=[np.asarray(v.values[role]) for role in roles]
                if any(t.shape!=(n,) or not np.isfinite(t).all() for t,n in zip(x,(4,2,1))):raise ValueError('invalid source publication head')
                a['values'][0,mode,state,k,:width]=np.concatenate(x);a['trained'][0,mode,state,k]=v.trained_before_ms
            if 'scores' in entry:
                heads=entry['six_cooperative_values'];score=np.asarray(entry['scores']);cutoff=int(entry['trained_before_ms'])
                if set(heads)!=set(SIDES) or cutoff>=now or cutoff<int(a['trained'][0,mode,state].max()) or score.shape!=(2,2) or not np.isfinite(score).all():raise ValueError('invalid cooperative score publication')
                joint=np.stack([heads[r] for r in SIDES])
                if joint.shape!=(6,4) or not np.isfinite(joint).all():raise ValueError('invalid cooperative receiver outputs')
                a['joint'][0,mode,state]=joint;a['scores'][0,mode,state]=score;a['joint_trained'][0,mode,state]=cutoff;a['joint_present'][0,mode,state]=1
        expected={(mode,name) for mode in (0,1) for name,*_ in CONFIG}
        if not set(candidates)<=expected:raise ValueError('foreign native policy variant')
        for mode in (0,1):
            keys={(mode,name) for name,*_ in CONFIG};present=keys&set(candidates)
            if not present:continue # before calibration exists: not a no-trade decision
            if present!=keys or not a['joint_present'][0,mode].all():raise ValueError('incomplete native policy route output')
            values=[candidates[mode,name] for name,*_ in CONFIG]
            if any(v not in (-1,0,1) for v in values):raise ValueError('invalid native policy route output')
            a['routes'][0,mode]=values
        self.db.execute('INSERT INTO offers VALUES (?,?,?,?)',(int(i),int(d),int(now),zlib.compress(a.tobytes(),1)))
        if self.external_sink is not None:self.external_sink(month,d,i,now,candidates,publications)
        self.count+=1;self.last_d=d;self.last_dt=now

    def commit(self,c,carry):
        if self.closed or not c.complete_native_month or self.count!=len(c.d) or carry['month']!=self.month or carry['offers']!=self.count or not carry['execution_parity'] or not carry['execution_finished']:raise ValueError('complete authenticated native execution and forecast population required')
        native,receipt=self.store._paths(self.month)
        if not complete_native_month(c,self.store.raw/f'month{self.month:02}.bin') or json.loads(receipt.read_text())!=carry or digest(native)!=carry['sha256']:raise ValueError('unqualified source carry for forward publication')
        self.db.commit();_verify_forward_identities(self.db,c);self.db.close();self.closed=True
        dst,meta=self.store._forward_paths(self.month);sha=digest(self.temp)
        r=dict(format=FORWARD_FORMAT,month=self.month,offers=self.count,sha256=sha,bytes=self.temp.stat().st_size,source_carry_sha256=carry['sha256'],quote_hash=carry['quote_hash'],origin_count=len(ORIGINS),reservation_states=7,schedules=2,source_domain='independent-native-forward-publication',fit_called=False,authority_changed=False)
        if dst.exists() or meta.exists():
            if not (dst.exists() and meta.exists()) or digest(dst)!=sha or json.loads(meta.read_text())!=r:raise ValueError('existing forward evidence differs; preserved')
            return r
        mt=self.temp.with_suffix('.json');mt.write_text(json.dumps(r,indent=2)+'\n')
        try:os.link(self.temp,dst);os.link(mt,meta)
        finally:mt.unlink(missing_ok=True)
        return r

    def close(self):
        if not self.closed:self.db.close();self.closed=True
        self.temp.unlink(missing_ok=True)


def _verify_forward_identities(db,c):
    count=db.execute('SELECT COUNT(*) FROM offers').fetchone()[0]
    if count!=len(c.d):raise ValueError('incomplete native forward evidence')
    for i,(j,d,dt) in enumerate(db.execute('SELECT i,d,dt FROM offers ORDER BY i')):
        if (i,int(c.d[i]),int(c.dt[i]))!=(j,d,dt):raise ValueError('native forward/source identity mismatch')


class NativeForwardEvidence:
    """Read the original received forecast rows for their actual consumers."""
    def __init__(self,store,month):
        self.c=store.read(month);dst,meta=store._forward_paths(month);self.r=json.loads(meta.read_text());r=self.r;_,source=store._paths(month);carry=json.loads(source.read_text())
        if r['format']!=FORWARD_FORMAT or r['month']!=month or r['offers']!=len(self.c.d) or r['source_carry_sha256']!=carry['sha256'] or r['quote_hash']!=carry['quote_hash'] or r['origin_count']!=len(ORIGINS) or r['reservation_states']!=7 or r['schedules']!=2 or r['fit_called'] or r['authority_changed'] or r['source_domain']!='independent-native-forward-publication' or dst.stat().st_size!=r['bytes'] or digest(dst)!=r['sha256']:raise ValueError('unqualified native forward evidence')
        self.db=sqlite3.connect(dst.resolve().as_uri()+'?mode=ro',uri=True);self.db.execute('PRAGMA query_only=ON')
        try:_verify_forward_identities(self.db,self.c)
        except BaseException:self.db.close();raise
        self.last=None

    def __enter__(self):return self
    def __exit__(self,*exc):self.db.close()
    def row(self,i):
        if self.last is not None and self.last[0]==i:return self.last[1]
        rec=self.db.execute('SELECT evidence FROM offers WHERE i=?',(int(i),)).fetchone()
        if rec is None:raise KeyError(i)
        a=np.frombuffer(zlib.decompress(rec[0]),FORWARD_DTYPE)
        if a.shape!=(1,):raise ValueError('invalid forward evidence width')
        self.last=(i,a[0]);return a[0]

    def publications(self,mode,receiver):
        """Lazy keyed view for the existing ReciprocalR99.fit_arguments."""
        if mode not in (0,1) or receiver not in SIDES:raise ValueError('invalid recipient')
        source=self;origins=tuple(o for o in ORIGINS if o[0][:2]==receiver)
        class View:
            def __bool__(self):return bool(len(source.c.d))
            def __contains__(self,key):
                m,i,st,r=key;return m==mode and r==receiver and 0<=i<len(source.c.d) and st in range(7)
            def __getitem__(self,key):
                if key not in self:raise KeyError(key)
                m,i,st,r=key;a=source.row(i);out={}
                for o in origins:
                    k=ORIGIN_INDEX[o];v=a['values'][m,st,k];cutoff=int(a['trained'][m,st,k]);now=int(source.c.dt[i]);width=ORIGIN_WIDTH[k]
                    if cutoff>=now or not np.isfinite(v[:width]).all():raise ValueError('in-fit or invalid restored publication')
                    heads={'direct':immutable(v[:4]),'economic':immutable(v[4:6])}
                    if width==7:heads['orientation']=immutable(v[6:7])
                    out[o]=Publication(m,o,i,now,st,cutoff,MappingProxyType(heads))
                return MappingProxyType(out)
        return View()

    def calibration(self,mode):
        if mode not in (0,1):raise ValueError('invalid native schedule')
        n=len(self.c.d);scores=np.empty((2,n,7,2),'f4');cutoffs=np.empty(n,'i8')
        for i in range(n):
            a=self.row(i);z=a['scores'][mode];t=a['joint_trained'][mode]
            if not a['joint_present'][mode].all() or not np.isfinite(z).all() or (t>=self.c.dt[i]).any():raise ValueError('genuine complete earlier cooperative forecasts required for calibration')
            scores[:,i]=z.transpose(1,0,2);cutoffs[i]=t.max()
        return MappingProxyType(dict(scores=immutable(scores),trained_before_ms=immutable(cutoffs),month=self.c.month,provenance='independent-native-forward-calibration'))
