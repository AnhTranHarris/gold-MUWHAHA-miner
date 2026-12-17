"""Original V12 fit and cooperation contracts, attached to true native book lanes.
Build arguments only: do not run a fit, calibration, or adaptive order policy.
Original source-domain frozen forecasts remain distinct from future book OOF banks.
"""
from dataclasses import dataclass
import inspect
import numpy as np
from scipy.linalg import solve
from v9_source import load
from v12_source import ROOT
from v12_book_inputs import ro

@dataclass(frozen=True)
class FitJob:
    name: str
    book: int
    side: int
    source: str
    X: np.ndarray
    Y: np.ndarray
    reg: float
    arguments: inspect.BoundArguments

@dataclass(frozen=True)
class CooperationInputs:
    recipient: int
    recipient_side: int
    teacher: int
    teacher_side: int
    receiver_rows: tuple
    teacher_rows: tuple

@dataclass(frozen=True)
class CalibrationHistory:
    """Paired outcome labels and source-domain contexts. OOF book forecasts are not invented."""
    book: int
    mode: int
    month: int
    Y: np.ndarray
    V: np.ndarray
    G: np.ndarray
    S: np.ndarray
    SS: np.ndarray
    VOL: np.ndarray
    FL: np.ndarray
    Z: np.ndarray
    source_path_scores: np.ndarray
    source_peer_sides: np.ndarray
    ready_ms: np.ndarray
    provenance: str='original frozen source forecasts; NOT new book OOF forecasts'
    def peer_history(self):return self.Y,self.V,self.G,self.S,self.source_path_scores,self.source_peer_sides
    def hierarchy_history(self):return self.Y,self.V,self.G,self.S,self.SS,self.VOL,self.FL,self.Z

class LearnerInputs:
    def __init__(self,bridge,count,cutoff):
        self.bridge=bridge;self.source=bridge.v12;self.cutoff=int(cutoff);self.own={};self.pairs={};self.jobs=[];self.calibration=[];self.peer_calibration={};self.unavailable=[]
        self.fit=load(ROOT/'original_v12/research.py',{'fit'},dict(solve=solve))['fit']
        self.original_peer=self.source.p['choose_peer'];self.original_hierarchy=self.source.c['hierarchical'];self.original_agreement=load(ROOT/'recover_r66_r68.py',{'r68_threshold'})['r68_threshold']
        for b in range(3):
            for s in range(2):
                self.own[b,s]=tuple(v[0] for i in range(count(b,s,-1,0)) if (v:=bridge.read(b,s,-1,0,i,self.cutoff)) is not None)
                for t in range(3):
                    if t==b:continue
                    for ts in range(2):
                        v=tuple(v for i in range(count(b,s,t,ts)) if (v:=bridge.read(b,s,t,ts,i,self.cutoff)) is not None)
                        self.pairs[b,s,t,ts]=CooperationInputs(b,s,t,ts,tuple(a for a,_ in v),tuple(z for _,z in v))
        for (b,s),rows in self.own.items():
            self._fit_jobs(b,s,rows)
        # Pair-based R66/R67/R68 histories can only originate in a paired virtual book.
        # Actual receives both independent teacher histories through its own incoming lanes.
        # No opposite-side Actual settlement is manufactured.
        for b in (1,2):
            for mode in (0,1):
                self.calibration.extend(self._history(b,mode))
        # Retain paired virtual histories per recipient, never merge books.
        for b in range(3):
            for s in range(2):
                for t in (1,2):
                    if t==b:continue
                    rows=tuple(z for ts in (0,1) for z in self.pairs[b,s,t,ts].teacher_rows)
                    for mode in (0,1):
                        self.peer_calibration[b,s,t,mode]=tuple(self._history(t,mode,rows))
    def _job(self,b,s,name,rows,Y,reg):
        if not rows:
            self.unavailable.append((b,s,name,'original population empty'));return
        X=ro(np.stack([r.basis for r in rows]).astype('f4'));Y=ro(np.asarray(Y,'f4'))
        if X.shape!=(len(rows),161) or len(Y)!=len(X) or not np.isfinite(X).all() or not np.isfinite(Y).all():raise ValueError('V12 fit contract')
        args=inspect.signature(self.fit).bind(X,Y,reg=reg)
        self.jobs.append(FitJob(name,b,s,'original_v12/research.py:fit',X,Y,reg,args))
    def _fit_jobs(self,b,s,rows):
        if not rows:self.unavailable.append((b,s,'all','no native eligible rows'));return
        Y=np.stack([r.target for r in rows]);self._job(b,s,'actual' if b==0 else 'probe',rows,Y,200. if b==0 else 100.)
        if b==0:
            self.unavailable.append((b,s,'paired/path/exclusive','unobserved opposite Actual side; use distinct virtual teacher lanes'));return
        for g in range(4):
            rr=tuple(r for r in rows if r.context[1]==g)
            if len(rr)>500:self._job(b,s,f'local_{g}',rr,np.stack([r.target for r in rr]),180.)
            else:self.unavailable.append((b,s,f'local_{g}','original <=500 sample fallback to global probe'))
        self._job(b,s,'path',rows,np.stack([r.path_target for r in rows]),150.)
        ex=tuple(r for r in rows if len(r.exclusive_target));self._job(b,s,'exclusive',ex,np.array([r.exclusive_target[0] for r in ex],'f4'),180.)
        def severity(r):return r.paired_cash if b==1 else -r.paired_cash
        v=tuple(r for r in rows if severity(r).max()>0 and severity(r)[0]!=severity(r)[1]);self._job(b,s,'virtual_unique',v,np.array([severity(r).argmax()==s for r in v],'f4'),200.)
    def _history(self,b,mode,packets=None):
        rows=[]
        # Exactly one source parent side per same anchor/schedule, not two duplicates.
        records=tuple(r for s in (0,1) for r in self.own[b,s]) if packets is None else packets
        seen=set()
        for r in records:
            s=int(r.evidence[5]);key=int(r.evidence[0])
            if self.source.parent_side(r.parent,mode)!=s or np.any(r.policy[14*mode+1:14*mode+11]<0) or key in seen:continue
            seen.add(key);rows.append(r)
        bymonth={}
        for r in rows:bymonth.setdefault(int(r.context[0]),[]).append(r)
        result=[]
        for month,rr in sorted(bymonth.items()):
            rr.sort(key=lambda a:int(a.context[4]));Y=[];G=[];S=[];SS=[];VOL=[];FL=[];Z=[];PS=[];PE=[];R=[]
            for a in rr:
                Y.append(a.paired_cash if b==1 else -a.paired_cash);G.append(int(a.context[1]));S.append(int(a.evidence[5]));r=dict(parent=a.parent,dt=int(a.context[2]),x=a.source_frame,g=int(a.context[1]));ss,vol,fl,z=self.source.meta_basis(mode,r,a.policy[14*mode:14*mode+14]);SS.append(ss[0]);VOL.append(vol[0]);FL.append(fl[0]);Z.append(z[0]);PS.append(self.source.fields(a.source_frame,mode)[2]);PE.append(self.source.peer_sides(a.parent,mode));R.append(int(self.bridge.q['t'][max(a.evidence[8],a.context[5])]))
            result.append(CalibrationHistory(b,mode,month,*map(ro,(np.asarray(Y,'i4'),np.ones(len(rr),'i4'),np.array(G,'i4'),np.array(S,'i1'),np.array(SS,'i4'),np.array(VOL,'f4'),np.asarray(FL,bool),np.asarray(Z,'f4'),np.asarray(PS,'f4'),np.asarray(PE,'i1'),np.array(R,'i8')))))
        return result
    def bind_original_source_calibration(self,history,query):
        """Bind original functions with a real later source context only; no fitting.
        This tests the preserved source-domain callback contract, NOT new-book OOF.
        The future training driver must supply independently fitted OOF banks per book.
        """
        m=int(query['month']);mode=history.mode
        if m<=history.month or history.ready_ms.max()>=int(query['dt']):raise ValueError('calibration history must precede query month')
        base=self.source.parent_side(query['parent'],mode);o=query['out'][14*mode:14*mode+14]
        if base<0 or np.any(o[1:11]<0):raise ValueError('query not source-eligible')
        g=np.array([query['g']],'i4');s=np.array([base],'i1');ss,vol,fl,z=self.source.meta_basis(mode,query,o)
        peers=self.source.peer_sides(query['parent'],mode)[None,:];sc=self.source.fields(query['x'],mode)[2][None,:]
        a=inspect.signature(self.original_peer).bind(history.peer_history(),g,s,peers,sc)
        b=inspect.signature(self.original_hierarchy).bind([history.hierarchy_history()],g,s,ss,vol,fl)
        # R68 exact source agreement meta regression target; bind by original parent side.
        # Source context only, no new book-specific OOF prediction or threshold is generated.
        c=[]
        for side in (0,1):
            k=(history.S==side)&(history.V>0)
            if not k.any():continue
            t0=history.Y[k,side];t1=history.Y[k,1-side];Y=np.column_stack([(t1>0).astype('f4')-(t0>0),np.tanh((t1.astype('f4')-t0)/100.)]).astype('f4')
            c.append(inspect.signature(self.fit).bind(ro(history.Z[k]),ro(Y),reg=220.))
        return a,b,tuple(c)
    def bind_agreement_threshold(self,history,predictions,forecast_ready_ms,model_prior_end_ms,query_month,query_ms):
        # New independent book OOF forecasts must be supplied by authorized
        # training later. This readiness adapter does not compute thresholds.
        p=np.asarray(predictions,'f4');f=np.asarray(forecast_ready_ms,'i8');prior=np.asarray(model_prior_end_ms,'i8')
        if p.shape!=history.V.shape or f.shape!=p.shape or prior.shape!=p.shape or not np.isfinite(p).all():raise ValueError('agreement prediction shape')
        if int(query_month)<=history.month or np.any(prior>=f) or np.any(f>=history.ready_ms) or history.ready_ms.max()>=int(query_ms):raise ValueError('agreement chronology')
        return inspect.signature(self.original_agreement).bind((history.Y,history.V,history.G,history.S,ro(p)))
