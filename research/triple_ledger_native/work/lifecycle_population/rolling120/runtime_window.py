"""Live receiver bounded to entry-anchor age <= 120,000 ms.
The MT5-style settlement journal is intentionally not imported here.
"""
from collections import Counter
from pathlib import Path
import ctypes as C, numpy as np, ast
WINDOW=120000;STATS=Counter()
P=C.c_void_p;I=C.c_int
def take(rows,now):
    # Monotonic received decision clock: binary search, not a full history scan.
    lo,hi=0,len(rows);cut=now-WINDOW
    while lo<hi:
        mid=(lo+hi)//2
        if int(rows[mid]['dt'])<cut:lo=mid+1
        else:hi=mid
    return rows[lo:]
def prune_records(records,times,now):
    return [r for r in records if now-WINDOW<=int(times[r['fill']])<=now]
def ridge_residual(math,X,Y,x,reg):
    """Original residual algebra with empty-data regularized prior (January).
    Every observation is current and independently matured. No old fitted
    in-run trade prior or fabricated labels; original ridge penalty retained.
    """
    p=X.shape[1];W=np.zeros((p,Y.shape[1]),'f4')
    inverse=np.eye(p,dtype='f8')/reg;inverse[0,0]=1.
    ix=np.arange(len(X))
    if x.ndim==2:return np.stack([math.residual(X,W,v,ix,Y,inverse) for v in x])
    return math.residual(X,W,x,ix,Y,inverse)
def install(ns):
    from r99_live_book_port import NativeR99Port
    from r99_operational_port import OperationalR99Port,OperationalR99BookConnection,SourceMath
    from r99_reciprocal_runtime import ReciprocalR99
    from restore_entry import RestoredEntryBank
    old=NativeR99Port.snapshot
    def snapshot(self,d,now):
        f=self.engine.hg_roll_first;f.argtypes=[P];f.restype=I
        first=f(self.handle)
        if first<0:raise RuntimeError('native book window mismatch')
        self._snapshot_cursor=max(self._snapshot_cursor,first)
        self._snapshot_records[:]=prune_records(self._snapshot_records,self._times,now)
        got=old(self,d,now)
        got[:]=prune_records(got,self._times,now)
        assert all(now-WINDOW<=int(self._times[r['fill']])<=now for r in got)
        STATS['snapshot_calls']+=1
        for b in range(3):STATS[f'book{b}_max_visible']=max(STATS[f'book{b}_max_visible'],sum(r['identity'][1]==b for r in got))
        STATS['native_expired_anchor_count']=max(STATS['native_expired_anchor_count'],first)
        return got
    NativeR99Port.snapshot=snapshot
    def connection(self):
        if self.last is None:raise ValueError('no received query')
        d,req=self.last;v=self.source;m=self.month;now=int(self.q['t'][d])
        if self._source_math is None:self._source_math=SourceMath()
        rows=take(v.rows,now)
        # Both decision and actual executable fill remain within received scope.
        records=[r for r in self.latest_records if int(r['fill'])>=int(rows[0]['d'])+1]
        c=OperationalR99BookConnection(self.q[:d+2],m,rows,np.stack([v.th[k,m][9] for k in range(2)]),np.array([v.fb[k,m][9] for k in range(2)]),records,complete_offer_journal=True,source_domain='strict 120s live operational ledger',math=self._source_math)
        if c.missing_source or c.dt.min()<now-WINDOW:raise ValueError('lost or stale operational source')
        STATS['connections']+=1;STATS['max_live_offer_rows']=max(STATS['max_live_offer_rows'],len(rows))
        return c,ReciprocalR99(c),req
    OperationalR99Port.current_connection=connection
    def predict(self,c,origin,role,state,now):
        b,s=c.lane_identity(origin);lane=c.lane(1,origin,now);ix,X,Y=lane['rows'][role]
        if len(ix)<4:return None
        ready=c.ready[b,ix,s]
        if role=='direct':
            _,_,_,_,branch,*_=c.source_book(1,b,now);ready=np.maximum(ready,branch[ix])
        if not (np.all(ready<now) and np.all(ix<len(c.d)-1) and np.all(c.dt[ix]>=now-WINDOW)):raise RuntimeError('stale or immature trade evidence')
        x=c.native_basis[s][-1]
        if role=='direct':x=c.math.r['statefeat'](np.repeat(x[None,:],7,axis=0),np.arange(7))
        # Same original source dimensions, ridge and residual equations, no
        # long historical in-run trade matrix. Distinct book/side/role.
        v=ridge_residual(c.math,X,Y,x,180 if role=='direct' else 220)
        STATS[f'book{b}_{s}_{role}_predictions']+=1
        self.stats[f'r99_{b}_{s}_{role}']+=1
        return np.asarray(v,'f8')
    RestoredEntryBank._predict=predict
    # V12 original forecast operates on the bounded c.d/c.cash already.
    # Avoid retaining old raw training examples in Speed10's fit-cache keys.
    root=Path(__file__).resolve().parents[2]/'mt5_baseline'/'restore_entry.py'
    cls=next(n for n in ast.parse(root.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='RestoredEntryBank')
    method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_v12')
    scope=dict(RestoredEntryBank._v12.__globals__);exec(compile(ast.Module(body=[method],type_ignores=[]),str(root),'exec'),scope)
    old_v12=scope['_v12']
    def v12(self,c,d):
        self.v12geom={k:v for k,v in self.v12geom.items() if k>=int(c.d[0])}
        return old_v12(self,c,d)
    RestoredEntryBank._v12=v12
    def source_direct(self,c,now):
        # Separate original pending offer teacher, not raw investor trade history.
        # Keep original 125s embargo and 90s branch calculation; eligible newly
        # matured labels live for 120s. No prior examples older than that.
        rows=self.v16.rows;a,Z=self.v16.arrays()
        dt=np.asarray(a['dt']);mature=np.array([r['mature'] for r in rows],bool)
        end=np.searchsorted(dt,dt+90000,side='right');bad=np.r_[0,np.cumsum(~mature)]
        ok=(dt+125000<now)&(dt+125000>=now-WINDOW)&(bad[end]==bad[np.arange(len(rows))])&(a['t']-dt<=2000)
        if ok.sum()<4:return None
        branch=self.v16.branch(1,a,Z,1);co=branch[:,5:9];st=branch[:,9].astype('i4')
        ix=np.flatnonzero(ok&(st>=0));self.stats['original_direct_training_max']=max(self.stats['original_direct_training_max'],len(ix))
        if len(ix)<4:return None
        v=a['y'][:,0]>0;y=a['y'][:,1:3].astype('f4');known=np.where(v[:,None],y,0)/100.;wins=v[:,None]&(y>0)
        # Corrected nine-source geometry from the exact selected source offers.
        data={'x':Z[ix,:140],'mask':np.asarray([rows[i]['raw_mask'] for i in ix],'i4')}
        result=[]
        for s in range(2):
            B=c.math.r['basis'](data,s)
            X=c.math.r['statefeat'](B,st[ix]);Y=np.column_stack([known[ix,s]-co[ix,0]/100,wins[ix,s].astype('f4')-co[ix,1],1-co[ix,2],(~v[ix]).astype('f4')-co[ix,3]]).astype('f4')
            x=c.math.r['statefeat'](np.repeat(c.native_basis[s][-1:],7,axis=0),np.arange(7))
            result.append(ridge_residual(c.math,X,Y,x,180))
        self.stats['original_all_offer_direct_surfaces']+=1
        STATS['delayed_source_teacher_calls']+=1
        return result
    RestoredEntryBank._source_direct=source_direct
