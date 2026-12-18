"""Follow-on to rolling120. Raw operational evidence stays anchored to 120s.
Delayed labels are training obligations, never published as old trade records.
Rank-one updates leave only learned coefficients/precision and one watermark.
"""
import ctypes as C
from collections import Counter
from pathlib import Path
import numpy as np
from adaptive import Bank
STATS=Counter()
BANK=Bank()
SOURCE_RELEASE=[]
D=Path(__file__).resolve().parent
lib=C.CDLL(str(D/'direct_teacher.so'));fn=lib.rolling_direct
P=C.c_void_p;I=C.c_int;L=C.c_int64
fn.argtypes=[I]+[P]*9+[I,L,P,P,P];fn.restype=I
WINDOW=120000
def update(key,x,y,event,reg):
    if BANK.update(key,x,y,event,reg):STATS['unique_updates']+=1
def predict(key,x,minimum=4):
    v=BANK.predict(key,x,minimum)
    if v is not None:STATS['predictions/'+'/'.join(map(str,key))]+=1
    return v
def direct(rows,b,now,th):
    r=rows[0];a=[np.ascontiguousarray(z,d) for z,d in [
       ([v['dt'] for v in rows],'i8'),([v['t'] for v in rows],'i8'),
       ([v['p'][1] for v in rows],'i1'),([v['mask'] for v in rows],'i4'),
       ([v['branch'][1] for v in rows],'f4'),(th,'f8'),
       ([v.get('_teacher_cash',np.zeros((3,2),'i4'))[b] for v in rows],'i4'),
       ([v.get('_teacher_known',np.zeros((3,2),'u1'))[b] for v in rows],'u1'),
       ([v.get('_teacher_ready',np.full((3,2),2**63-1,'i8'))[b] for v in rows],'i8')]]
    pre=np.ascontiguousarray(r['pre'][1,1],'i8');out=np.zeros(4,'f4');info=np.zeros(3,'i4')
    ok=fn(len(rows),*[v.ctypes.data for v in a],b,int(now),pre.ctypes.data,out.ctypes.data,info.ctypes.data)
    return bool(ok),out,info
def teacher_rows(v,c,now):
    # Compact suspended labels from independently observed native book data.
    # Only teacher can see these; the live R99 connection is already bounded.
    for rec in c.original_native_records:
        row=v.rows[v.ids[int(rec['fill'])-1]];b,s=rec['identity'][1:]
        if '_teacher_known' not in row:
            row['_teacher_cash']=np.zeros((3,2),'i4');row['_teacher_known']=np.zeros((3,2),'u1');row['_teacher_ready']=np.full((3,2),2**63-1,'i8')
        rd=int(c.q['t'][rec['ready']])
        if rd>=now:raise RuntimeError('immature teacher packet')
        row['_teacher_cash'][b,s]=rec['cash'];row['_teacher_known'][b,s]=1;row['_teacher_ready'][b,s]=rd
    for i,r in enumerate(v.rows):
        if int(r['dt'])+125000>=now:break
        if r.get('_book_teacher_done'):continue
        r['_book_teacher_done']=True
        if '_teacher_known' not in r:continue
        rows=[z for z in v.rows[i:] if z['dt']<=r['dt']+90000]
        th=np.full(2,np.inf) if v.fb[1,v.month][9] else v.th[1,v.month][9]
        for b in range(3):
            if not r['_teacher_known'][b].any():continue
            ok,co,info=direct(rows,b,now,th)
            if not ok or info[0]<0 or info[1]:
                STATS['direct_censored']+=1;continue
            for s in range(2):
                if not r['_teacher_known'][b,s] or r['_teacher_ready'][b,s]>=now:continue
                obj=float(r['_teacher_cash'][b,s])*(-1 if b==2 else 1)/100.
                x=v.corrected_basis(r['x'][:140],r['raw_mask'],s)
                X=c.math.r['statefeat'](x,int(info[0]))[0]
                Y=np.array([obj-co[0]/100.,float(obj>0)-co[1],1-co[2],-co[3]],'f4')
                update(('book',b,s,'direct'),X,Y,int(r['d']),180)
                STATS['direct_teacher_labels']+=1
    # All earlier branches processed in order. A younger branch cannot need an
    # older offer as a future child; pre-state already captured at decision.
    n=0
    for r in v.rows:
        if r['dt']>=now-WINDOW or not r.get('_source_done') or not r.get('_book_teacher_done'):break
        n+=1
    if n:
        STATS['source_rows_expired']+=n
        del v.rows[:n];del v.times[:n];v.ids={int(r['d']):i for i,r in enumerate(v.rows)}
    STATS['max_source_pending_rows']=max(STATS['max_source_pending_rows'],len(v.rows))
    STATS['max_source_pending_age_ms']=max(STATS['max_source_pending_age_ms'],now-int(v.rows[0]['dt']))
def install(ns):
    from r99_operational_port import OperationalR99Port
    from restore_entry import RestoredEntryBank
    from inherited_dual_entry.forward_entry import ForwardOperationalR99Port
    import types
    v=ns['v16'];v12=ns['v12']
    # At native kind=1 release, the original 90s counter is already exact.
    # A source callback can run at the incoming fill quote; do not use it for
    # the preceding decision. Stamp at next witnessed offer, consume strictly later.
    oldteach=v.teach
    def teach(m,d,kind,y):
        result=oldteach(m,d,kind,y)
        if kind:
            r=v.rows[v.ids[d]];r['_source_done']=True
            a=np.asarray(result).reshape(2,11)[1];st=int(a[9])
            if st>=0 and r['t']-r['dt']<=2000:
                for s in (0,1):
                    x=v.r['statefeat'](v.corrected_basis(r['x'][:140],r['raw_mask'],s),st)[0]
                    ok=bool(y[0]>0);obj=float(y[1+s])/100 if ok else 0
                    target=np.array([obj-a[5]/100,float(ok and obj>0)-a[6],1-a[7],float(not ok)-a[8]],'f4')
                    SOURCE_RELEASE.append([int(d),s,x,target,None])
        return result
    v.teach=teach
    old_connection=OperationalR99Port.current_connection
    def connection(self):
        c,rr,req=old_connection(self);now=int(c.dt[-1]);teacher_rows(self.source,c,now)
        # January-only V12 source current evidence and completed 32-second labels.
        # Do not erase incomplete callbacks, nor apply this to previous-month calibration.
        for d,r in list(v12.rows.items()):
            if r['label'] is not None and r['dt']<now-WINDOW:
                del v12.rows[d];STATS['v12_rows_expired']+=1
        STATS['max_v12_pending_rows']=max(STATS['max_v12_pending_rows'],len(v12.rows))
        return c,rr,req
    OperationalR99Port.current_connection=connection
    old_offer=ForwardOperationalR99Port.on_offer
    def on_offer(self,source,row):
        old_offer(self,source,row)
        # Reporting identity only: final coverage assertion uses d. No features,
        # labels or old trade outcomes here, and no predictor consumes this list.
        self.offer_history[-1]={'d':int(row['d'])}
    ForwardOperationalR99Port.on_offer=on_offer
    def pred(self,c,origin,role,state,now):
        b,s=c.lane_identity(origin);key=('book',b,s,role)
        if role!='direct':
            ix,X,Y=c.lane(1,origin,now)['rows'][role]
            for j,x,y in zip(ix,X,Y):
                if c.dt[j]<now-WINDOW or c.ready[b,j,s]>=now:raise RuntimeError('noncausal book fit')
                update(key,x,y,int(c.d[j]),220)
        x=c.native_basis[s][-1]
        if role=='direct':x=c.math.r['statefeat'](np.repeat(x[None,:],7,axis=0),np.arange(7))
        got=predict(key,x)
        if got is not None:
            self.stats[f'r99_{b}_{s}_{role}']+=1
            return got
        return None
    RestoredEntryBank._predict=pred
    def source(self,c,now):
        fill_time=int(c.t[-1]);remaining=[]
        for e in SOURCE_RELEASE:
            if e[-1] is None:e[-1]=fill_time
            if e[-1]<now and e[0]<c.d[-1]:
                d,s,x,y,_=e;update(('source',s,'direct'),x,y,d,180);STATS['source_teacher_labels']+=1
            else:remaining.append(e)
        SOURCE_RELEASE[:]=remaining
        result=[predict(('source',s,'direct'),c.math.r['statefeat'](np.repeat(c.native_basis[s][-1:],7,axis=0),np.arange(7))) for s in (0,1)]
        if any(x is None for x in result):return None
        self.stats['original_all_offer_direct_surfaces']+=1
        return result
    RestoredEntryBank._source_direct=source
    def r61(self,c,d):
        row=self.v12.rows.get(d)
        if row is None:return None
        g=int(row['g'])
        if not 0<=g<4:return None
        def basis(r,s):
            x=np.asarray(r['x'],'f4')
            return self.f12['basis'](x[:160].reshape(1,2,80),x[160:220][None,:],np.array([r['g']]),s)[0]
        for j,dd in enumerate(c.d[:-1]):
            r=self.v12.rows.get(int(dd))
            if r is None:continue
            pair=bool(c.known[1,j].all() and (c.ready[1,j]<c.dt[-1]).all())
            cash=c.cash[1,j]
            for s in (0,1):
                x=basis(r,s);eid=int(dd)
                if pair:
                    y=self.f12['targ'](cash[None,:],s)[0]
                    update(('r61',s,'probe'),x,y,eid,100)
                    update(('r61',s,'local',int(r['g'])),x,y,eid,180)
                    if cash.max()>0 and cash[0]!=cash[1]:
                        update(('r61',s,'orientation'),x,np.array([cash.argmax()==s],'f4'),eid,200)
                if c.known[0,j,s] and c.ready[0,j,s]<c.dt[-1]:
                    a=c.cash[0,j,s];y=np.array([a>0,np.arcsinh(a/100.),a>20],'f4')
                    update(('r61',s,'actual'),x,y,eid,200)
                if self.source_complete and r['label'] is not None and r['teacher']<d and r['label'][0]>0:
                    y=self.f12['targ'](r['label'][None,1:3],s)[0]
                    update(('r61_source',s,'probe'),x,y,eid,100)
                    update(('r61_source',s,'local',int(r['g'])),x,y,eid,180)
        out=[]
        for s in (0,1):
            x=basis(row,s);origin='r61_source' if BANK.count(('r61_source',s,'probe'))>=4 else 'r61'
            p=predict((origin,s,'probe'),x);local=predict((origin,s,'local',g),x,501)
            ap=predict(('r61',s,'actual'),x);vp=predict(('r61',s,'orientation'),x)
            if p is None or ap is None or vp is None:return None
            lp=p if local is None else .45*p+.55*local
            out.append((p[None,:],lp[None,:],ap[None,:],np.clip(vp,0,1)))
        self.stats['r61_adviser_packets']+=1
        return self.f12['scorepack'](out)[0][0],out
    RestoredEntryBank._v12=r61
    # Bounded decision geometry; no full month V12 geometry cache.
    STATS['installed']=1
def receipt():
    return dict(stats=dict(STATS),**BANK.receipt(),pending_source_release=len(SOURCE_RELEASE))
