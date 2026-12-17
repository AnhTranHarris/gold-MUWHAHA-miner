"""Original 4B fit, calibration, two-month memory and native model contracts.
Connection-only: all tests must leave training disabled. Native learned states
are never populated using historical source coefficients.
"""
from dataclasses import dataclass
from types import MappingProxyType
from inspect import signature
import numpy as np
from h06r4b_policy_runtime import B,O,H,W,D,NA,MODES,LAT,GATE_NAMES,LANES,lane_teacher,PolicyEvent,choices,ro,score,grade
from h06r4c_pretraining import H06R4CSource
from h06r4b_source import fit_argument_checks

@dataclass(frozen=True)
class Identity:
    lane:tuple; origin:str; teacher:tuple; decision_month:int; prior_month:int; frontier:int
@dataclass(frozen=True)
class Memory:
    lane:tuple;origin:str;teacher:tuple;month:int;frontier:int;table:np.ndarray
@dataclass(frozen=True)
class State:
    identity:Identity;banks:object;gates:object;memory:object=None

def full_frontier(month):
    return (W.parent/'tl_range05_scratch/raw'/f'month{month:02}.bin').stat().st_size//16

def validate_memory(mem,lane,origin,month):
    if not isinstance(mem,Memory) or (mem.lane,mem.origin,mem.teacher,mem.month,mem.frontier)!=(lane,origin,lane_teacher(lane,origin),month,full_frontier(month)):raise ValueError('4B memory domain/month/full frontier')
    if mem.table.shape!=(6,6,6) or mem.table.flags.writeable or not np.isfinite(mem.table).all():raise ValueError('4B invalid native memory')
    if np.any(mem.table[3*(1-mem.teacher[1]):3*(1-mem.teacher[1])+3]!=0):raise ValueError('4B cross-side native memory')
    return mem.table

def validate_state(st,month):
    if not isinstance(st,State):raise ValueError('4B typed native state required')
    i=st.identity;t=lane_teacher(i.lane,i.origin)
    if i.teacher!=t or i.decision_month!=month or i.prior_month!=month-1:raise ValueError('4B native state chronology/identity')
    if set(st.banks) not in (set(),set(MODES)) or set(st.gates)!=set(GATE_NAMES):raise ValueError('4B native schema')
    if any(v not in (0,10,25,50,100,1e9) for v in st.gates.values()):raise ValueError('4B original threshold schema')
    if not st.banks and any(v<1e8 for v in st.gates.values()):raise ValueError('4B no-model gate must stay disabled')
    if st.banks:
        if i.prior_month<1 or i.frontier!=full_frontier(i.prior_month):raise ValueError('4B native model requires complete earlier month')
        for m,v in st.banks.items():
            width=O['basis'](np.zeros((1,40),'f4'),'uniform' if m=='cost' else 'joint').shape[1]
            if v.shape!=(6,width,31) or v.flags.writeable or not np.isfinite(v).all():raise ValueError('4B model shape')
        if month>2 and st.memory is None:raise ValueError('4B complete native m-2 memory required')
    if st.memory is not None:validate_memory(st.memory,i.lane,i.origin,month-2)
    return i.lane,i.origin

class NativePolicyEvent(PolicyEvent):
    def __init__(self,*args,states=(),**kw):
        super().__init__(*args,**kw);self.states={};self.state_reads=0
        for st in states:
            k=validate_state(st,self.month)
            if k in self.states:raise ValueError('4B duplicate native state')
            self.states[k]=st
    def observe(self,*args):
        if not super().observe(*args):return 0
        try:
            e=self.events[args[0],args[2],args[3]];native={};off=e['event']-e['fill']
            for k in e['routes']&self.states.keys():
                st=self.states[k];self.state_reads+=1
                if not st.banks:continue # No learned forecast or borrowed coefficients.
                data=(e['x'][None,None,:],np.array([[off]],'i4'),np.array([[e['g']]],'i1'),np.full((1,1),NA,'i4'),np.full((1,1,6),3,'i1'),np.full((1,1,6),NA,'i4'),np.full((1,1,6),-1,'i4'),np.array([[e['mark']]],'i4'))
                ff={m:B['predict'](data,v,m) for m,v in st.banks.items()};native[k]=choices(dict(e,forecasts=ff),st.gates,None if st.memory is None else st.memory.table)
            if native:e['native_choices']=native
            return 1
        except Exception as exc:self.error=repr(exc);return 0

class Fold:
    def __init__(self,receiver,lane,origin,next_month,lag=None):
        self.receiver=receiver;self.live=receiver.live;self.lane=lane;self.origin=origin;self.teacher=lane_teacher(lane,origin);self.month=next_month
        if next_month!=self.live.month+1 or not 2<=next_month<=9:raise ValueError('4B earlier-month fit only')
        self.identity=Identity(lane,origin,self.teacher,next_month,next_month-1,self.live.cutoff);self.complete=self.live.cutoff==full_frontier(next_month-1);self.lag=lag
        if lag is not None:validate_memory(lag,lane,origin,next_month-2)
        self.ps=[receiver.cache[p['identity']] for p in receiver.parent.origin_rows(lane,origin,min(self.live.cutoff,receiver.parent.cutoff)) if p['identity'] in receiver.cache]
        if not self.ps:raise ValueError('4B no mature independent native paths')
        self.f=np.asarray([p['fill'] for p in self.ps],'i4');self.s=np.asarray([p['side'] for p in self.ps],'i1');self.r=np.asarray([p['r'] for p in self.ps],'i4');self.ready=np.asarray([p['ready'] for p in self.ps],'i4');assert (self.ready<self.live.cutoff).all()
        self.data=tuple(ro(np.concatenate([p['data'][i] for p in self.ps])) for i in range(8));self.base=[p['grades']['reference'] for p in self.ps];self.sign=-1 if self.teacher[0]==2 else 1
        # Preserve raw economic outcomes and hazard category semantics; only the
        # native book's economic objective is sign-oriented. Missing stays NA.
        d=list(self.data)
        for i in (3,5):d[i]=ro(np.where(d[i]==NA,NA,self.sign*d[i]).astype('i4'))
        self.fit_data=tuple(d);self.rv=np.asarray([self.sign*v[0][0] for v in self.base],'i4');self.rk=np.asarray([v[0][1] for v in self.base],bool)
        self.days=self.live.q['t'][self.f]//86400000;src=receiver.calendar_days;self.split=int(src[int(len(src)*.65)]*86400000)
        self.mask=ro((self.live.q['t'][self.f]+30000<self.split)&(self.live.q['t'][self.ready]<self.split));self.cal=ro(self.live.q['t'][self.f]>=self.split);assert not (self.mask&self.cal).any()
        self.groups=fit_argument_checks(self.fit_data,self.mask,self.rv,self.rk)
    def _grade(self,req):
        return [p['grades']['reference'] if int(v)==p['r'] else grade(self.live,p['fill'],p['side'],int(v),p['ready']) for p,v in zip(self.ps,req)]
    def _score(self,req,rows,mask):
        idx=np.flatnonzero(mask);return [score(self.live.q,self.f[idx],self.s[idx],self.r[idx],req[idx],[rows[i] for i in idx],[self.base[i] for i in idx],li,self.sign) for li in range(2)]
    def fit(self,*,training_authorized=False):
        if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
        if not self.complete:raise ValueError('4B unrestricted earlier native month required')
        if self.month>2 and self.lag is None:raise ValueError('4B older independent native memory required')
        banks={m:ro(B['fit'](self.fit_data,self.mask,self.rv,self.rk,m)) for m in MODES};gates={k:1e9 for k in GATE_NAMES}
        for mode,co in banks.items():
            pred=B['predict'](self.data,co,mode)
            for name in GATE_NAMES:
                if not name.startswith(mode+'_'):continue
                best=0;role=name[len(mode)+1:].removesuffix('_memory');mem=self.lag.table if self.lag is not None and name.endswith('_memory') else None
                for t in (0,10,25,50,100):
                    req=B['policy'](self.r,self.data,pred,mode,role,t,mem);rows=self._grade(req);z=self._score(req,rows,self.cal);delta=min(v['delta_cents'] for v in z);lost=max(v['lost_known'] for v in z);n=int((req[self.cal]!=self.r[self.cal]).sum())
                    if delta>best and lost==0 and n>=30:
                        daily=[min(v['delta_cents'] for v in self._score(req,rows,self.cal&(self.days==day))) for day in np.unique(self.days[self.cal])]
                        if len(daily)>1 and np.mean(daily)-np.std(daily,ddof=1)/np.sqrt(len(daily))>0:gates[name]=t;best=delta
        out=State(self.identity,MappingProxyType(banks),MappingProxyType(gates),self.lag);validate_state(out,self.month);return out

def bind_calendar(receiver):
    src=H06R4CSource(W.parent/'tl_range05_scratch/raw'/f'month{receiver.live.month:02}.bin',receiver.live.month);_,f,_,_=src.sample('R99 broad');receiver.calendar_days=ro(np.unique(src.q['t'][f]//86400000));return receiver

from h06r4b_policy_runtime import Receiver,event_requests,NAMES
from collections import Counter
class NativeReceiver(Receiver):
    def __init__(self,parent,live):
        super().__init__(parent,live);self.native_scores=[];self.native_memory={};self.native_stats=Counter();self._calendar_bound=False
    def fold(self,lane,origin,next_month,lag=None):
        if not self._calendar_bound:bind_calendar(self);self._calendar_bound=True
        return Fold(self,lane,origin,next_month,lag)
    def consume_native(self):
        for key,st in self.live.states.items():
            lane,origin=key;teacher=lane_teacher(lane,origin);sign=-1 if teacher[0]==2 else 1
            ps=[self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,min(self.live.cutoff,self.parent.cutoff)) if p['identity'] in self.cache]
            if not ps:continue
            f=np.array([p['fill'] for p in ps],'i4');s=np.array([p['side'] for p in ps],'i1');r=np.array([p['r'] for p in ps],'i4');data=tuple(ro(np.concatenate([p['data'][i] for p in ps])) for i in range(8));base=[p['grades']['reference'] for p in ps];requests=[];grades=[]
            for p in ps:
                d=p['data'];trade=p['identity'][0];rows=[]
                for i in np.flatnonzero(d[1][0]>0):
                    e=self.live.events[trade,p['side'],int(p['fill']+d[1][0,i])];assert key in e['routes'];self.native_stats['state_recipient_landmarks']+=1
                    if st.banks:rows.append((i,{'choices':e['native_choices'][key]}))
                req=event_requests(p['r'],d,rows);gg={n:p['grades']['reference'] if v==p['r'] else grade(self.live,p['fill'],p['side'],v,p['ready']) for n,v in req.items()};requests.append(req);grades.append(gg)
                self.native_stats['native_paths']+=1
            for n in requests[0]:
                req=np.array([p[n] for p in requests],'i4');rows=[g[n] for g in grades]
                for li in range(2):self.native_scores.append(dict(lane=lane,origin=origin,teacher=teacher,policy=n,latency=LAT[li],signed=score(self.live.q,f,s,r,req,rows,base,li),objective=score(self.live.q,f,s,r,req,rows,base,li,sign)))
            name='reanchor_joint_memory';rq=np.array([p[name] for p in requests],'i4');v=np.array([g[name][0][0] for g in grades]);k=np.array([g[name][0][1] for g in grades]);d=list(data)
            for i in (3,5):d[i]=ro(np.where(d[i]==NA,NA,sign*d[i]).astype('i4'))
            table=ro(B['memory'](tuple(d),rq,sign*v,k));self.native_memory[key]=table;self.native_stats['memory_coordinates']+=table.size;self.native_stats['state_origins']+=1
        self.native_stats['state_event_reads']=self.live.state_reads;self.native_stats['score_rows']=len(self.native_scores)
        return dict(self.native_stats,fit_called=False,authority_changed=False)
    def export_memory(self,lane,origin):
        if self.live.cutoff!=full_frontier(self.live.month):raise ValueError('4B cannot export partial native month as complete memory')
        out=Memory(lane,origin,lane_teacher(lane,origin),self.live.month,self.live.cutoff,self.native_memory[lane,origin]);validate_memory(out,lane,origin,self.live.month);return out

def untrained_states(month):
    for lane in LANES:
        for origin in ('own','peer'):
            if origin=='peer' and lane[2]<0:continue
            yield State(Identity(lane,origin,lane_teacher(lane,origin),month,month-1,0),MappingProxyType({}),MappingProxyType({k:1e9 for k in GATE_NAMES}))
