"""H06R cycles 1–3 and APEEG 4A: original history publication and prior folds.

Only matured native path descriptors and recipient ownership are persisted. The
unchanged native scanners rebuild each prior lane on the pinned quote tape.
Original historical schedules, source folds, and native book folds are distinct.
No learner, calibration selection, or policy authority is executed here.
"""
from pathlib import Path
from functools import lru_cache, partial
from types import SimpleNamespace
from inspect import signature
import ast, hashlib, json
import numpy as np
from native_prior_handoffs import CommittedHistory, digest
from h06r_cycles123_connection import Cycle123Receiver, SourceCycles, CONFIGS, R, U, V, D, E, T, W, freeze, ro, original_defs
from h06r4a_native_connection import GridReceiver, POLICIES, MODES, source_functions
from h06r4c_pretraining import H06R4CSource, H, A, gaps

SCHEMA='h06r-cycles123-grid4a-native-v1'
DAY=86400000
PINS={m['month']:m for m in json.loads((W/'R99_ORIGINAL_SOURCE_INPUTS.json').read_text())['months']}

def plain(x):
    if isinstance(x,np.generic):return x.item()
    if isinstance(x,np.ndarray):return x.tolist()
    raise TypeError(type(x).__name__)

def pin(tape,month):
    p=PINS[int(month)]; tape=Path(tape)
    if tape.stat().st_size!=16*p['quotes'] or digest(tape)!=p['raw_sha256']:
        raise ValueError('H06R original full tape identity')
    return p

def validate(front):
    records=front.records; q=front.q; cutoff=int(front.cutoff)
    if len(q)!=cutoff or cutoff<=1:raise ValueError('H06R exclusive quote frontier')
    ids=set(); keys=set()
    for m in records:
        b,s=map(int,(m['book'],m['side'])); f,e,ready=map(int,(m['fill'],m['exit'],m['ready']))
        identity=tuple(m['identity'])
        if identity in ids or identity[1:]!=(b,s) or not(0<=f<ready<cutoff) or e>=ready or b not in (0,1,2) or s not in (0,1):
            raise ValueError('H06R invalid native path descriptor')
        ids.add(identity)
        if len(m['reference_known'])!=len(m['reference_cash']) or len(m['reference_known']) not in (2,3):raise ValueError('H06R reference shape')
    for route in front.lane_map:
        key=ast.literal_eval(route['key']); lane,role=key; t=tuple(route['teacher'])
        if key in keys or role not in ('own','peer') or t!=(tuple(lane[:2]) if role=='own' else tuple(lane[2:])):
            raise ValueError('H06R recipient identity')
        keys.add(key)
        js=route['paths']
        if len(set(js))!=len(js) or any(j<0 or j>=len(records) or tuple(records[j]['identity'][1:])!=t for j in js):
            raise ValueError('H06R path ownership')
    return len(keys)

def publish(front,source_tape,path,complete):
    p=pin(source_tape,front.month); n=validate(front); count=len(front.q)
    if complete and count not in (p['quotes'],p['quotes']-1):raise ValueError('H06R prefix cannot be a full month')
    original=np.memmap(source_tape,freeze.Q,'r')[:count]
    quote_hash=hashlib.sha256(memoryview(front.q)).hexdigest()
    if hashlib.sha256(memoryview(original)).hexdigest()!=quote_hash:raise ValueError('H06R native quote prefix mismatch')
    m=dict(schema=SCHEMA,month=int(front.month),quote_count=count,quote_sha256=quote_hash,tape_sha256=p['raw_sha256'],complete_month=bool(complete),records=front.records,lanes=front.lane_map,fit_called=False,authority_changed=False)
    np.savez_compressed(path,meta=np.asarray(json.dumps(m,default=plain)))
    return dict(complete_month=bool(complete),history_sha256=digest(path),native_paths=len(front.records),recipient_origins=n,recipient_lanes=len({ast.literal_eval(x['key'])[0] for x in front.lane_map}),fit_called=False,authority_changed=False)

def reopen(path,tape,expected,decision_ms,*,diagnostic=False):
    if digest(path)!=expected:raise ValueError('H06R history checksum')
    with np.load(path,allow_pickle=False) as z:m=json.loads(str(z['meta']))
    p=pin(tape,m['month'])
    if m['schema']!=SCHEMA or m['tape_sha256']!=p['raw_sha256'] or m['fit_called'] or m['authority_changed'] or (not diagnostic and not m['complete_month']):raise ValueError('H06R native history provenance')
    count=int(m['quote_count'])
    if m['complete_month'] and count not in (p['quotes'],p['quotes']-1):raise ValueError('H06R incomplete full history')
    q=np.memmap(tape,freeze.Q,'r')[:count]
    if len(q)!=count or hashlib.sha256(memoryview(q)).hexdigest()!=m['quote_sha256'] or int(q['t'][-1])>=decision_ms:raise ValueError('H06R prior chronology')
    records=[dict(r,reference_known=np.asarray(r['reference_known'],bool),reference_cash=np.asarray(r['reference_cash'],'i8')) for r in m['records']]
    front=Cycle123Receiver(q,m['month'],count,records,m['lanes']);validate(front)
    return front

def january(q,lanes,cutoff):
    from h00_h01_january_connection import january_front
    p=january_front(q,lanes,cutoff)
    # The earlier R5 book evidence has endpoints but no authenticated Actual
    # request offsets. Do not manufacture requests from actual exit indices.
    records=[dict(r,reference=-1,reference_known=np.zeros(3,bool),reference_cash=np.zeros(3,'i8')) for r in p.records]
    return Cycle123Receiver(p.q,1,p.cutoff,records,p.lane_map)

class OriginalFolds:
    def __init__(self,tape,decision_month):
        self.month=int(decision_month); self.tape=Path(tape)
        if not 2<=self.month<=9:raise ValueError('original H06R first model is February')
        pin(tape,self.month-1)
        self.q=np.memmap(tape,freeze.Q,'r');self.cycles=SourceCycles(self.q,self.month-1)
        self.grid=H06R4CSource(tape,self.month-1)
    @lru_cache(maxsize=12)
    def split(self,cycle,config):
        if cycle=='4A':
            _,f,_,_=self.grid.sample();days=np.unique(self.q['t'][f]//DAY)
            return int(days[int(len(days)*.65)]*DAY)
        f,s,r=self.cycles.schedule(config)
        if cycle in (1,2):
            if config==CONFIGS[3]:raise ValueError('original stress schedule does not refit')
            ix=np.sort(np.random.default_rng(67100+self.month-1+CONFIGS.index(config)*100).choice(len(f),min(10000,len(f)),False));f=f[ix]
        days=np.unique(self.q['t'][f]//DAY);return int(days[max(1,int(.65*len(days)))]*DAY)
    def fit(self,cycle,config):
        jobs=self.cycles.prior_fold(config,self.month,cycle);split=self.split(cycle,config)//DAY
        if cycle in (1,2):
            f,side,r=self.cycles.schedule(config)
            ix=np.sort(np.random.default_rng(67100+self.month-1+CONFIGS.index(config)*100).choice(len(f),min(10000,len(f)),False));f,side,r=f[ix],side[ix],r[ix]
            days=self.q['t'][f]//DAY
            if cycle==1:
                d=jobs['tick'].arguments['data'];calibration=partial(R['calibrate'],self.q,gaps(self.q),f,side,r,d,days,split)
            else:
                d=jobs['cash'].arguments['d'];calibration=partial(U['calibration'],self.q,f,side,r,d,days,split)
        else:
            a=jobs.arguments;days=a['days'];calibration=partial(V['calibrate'],a['r'],a['vs'],a['ks'],days,split);jobs={'router':jobs}
        return dict(fits=jobs,calibration=calibration,split_ms=split*DAY,source_rows=len(days),calibration_rows=int((days>=split).sum()),fit_called=False)
    def grid_fit(self):
        f,s,r,d,rv,rk,split=self.grid.fit_data(self.month)
        mask=ro(self.q['t'][f]+30000<split);cal=ro(self.q['t'][f]>=split);func=source_functions(rv,rk)
        return dict(fits={mode:signature(func['fit']).bind(d,mask,mode) for mode in MODES},memory=signature(func['memfit']).bind(d,mask,rv,rk),calibration=partial(self.grid.calibration_inputs,self.month,(f,s,r,d,rv,rk,split)),fit_rows=int(mask.sum()),calibration_rows=int(cal.sum()),sample_rows=len(f),split_ms=split,fit_called=False)

class NativeFolds:
    def __init__(self,front,original,decision_ms,*,diagnostic=False):
        if original.month!=front.month+1 or int(front.q['t'][-1])>=decision_ms:raise ValueError('H06R native fold chronology')
        self.front=front;self.original=original;self.decision_ms=int(decision_ms);self.diagnostic=bool(diagnostic);self.grid=None
    def cycle(self,cycle,key,config):
        if cycle not in self.front.lanes:self.front.connect(cycle)
        split=self.original.split(cycle,config); h=self.front.lanes[cycle].get(key)
        if h is None:return dict(fits={},calibration_rows=0,fit_rows=0,split_ms=split,fit_called=False,training_eligible=False)
        q=self.front.q;ready=np.asarray(h['ready'],'i4');eligible=q['t'][ready]<self.decision_ms;f=h['fill'];side=h['side'];days=h['days'];mature_fit=q['t'][ready]<split
        fit=eligible&mature_fit&(q['t'][f]<split-(0 if cycle==1 else 30000));cal=eligible&(q['t'][f]>=split)
        # Restrict cycle 1 by actual maturity before its source day partition.
        # Cycles 2/3 take an explicit fit mask; no future labels are backdated.
        if cycle==1:
            d=tuple(ro(a[fit]) for a in h['data']);bindings={k:signature(R['fit_sample']).bind(d,days[fit],split//DAY,k) for k in ('tick','joint')}
        elif cycle==2:
            bindings={k:signature(U['fit_policy']).bind(h['data'],fit,days,k) for k in ('cash','risk')}
        else:
            ps=h['packets'];r=np.concatenate([p['policies'][config]['requests'] for p in ps]);vs=np.concatenate([p['policies'][config]['objective_values'] for p in ps],axis=1);ks=np.concatenate([p['policies'][config]['known'] for p in ps],axis=1)
            bindings={'router':signature(V['train']).bind(q,f,side,h['context'],r,days,fit,vs,ks)}
        # All original frozen alternatives and their native known/unknown
        # grades are retained on the original held-out date partition. No
        # threshold is selected and no retrospective request becomes actual.
        evidence=tuple(p['policies'][config] for i,p in enumerate(h['packets']) if cal[i])
        if cycle==3:
            calibration=partial(V['calibrate'],r,vs,ks,days,split//DAY)
        else:
            # Original calibration functions receive an explicit native grade
            # adapter. The original threshold loops, utility, and score rules
            # are unchanged; endpoints, unknown requests, and Loss objective
            # remain in the independent native book's observation domain.
            ps=h['packets'];book=h['teacher'][0];gap=gaps(q)
            ex=np.array([p['meta']['exit'] for p in ps],'i4')
            end=np.array([p['meta']['exit'] if book==0 else p['meta']['ready']-1 for p in ps],'i4')
            valid=(ex>f)&(ex<ready)&(q['t'][np.maximum(ex,0)]-q['t'][f]<=30000)&(gap[np.maximum(ex,0)]==gap[f])
            ref=np.array([p['meta']['reference'] for p in ps],'i4') if book==0 else (ex-f-1).astype('i4')
            known=valid&(ref>0)&(f+ref+1==ex)
            if book==0:known &= np.asarray([bool(p['meta']['reference_known'][0]) for p in ps])
            ref=np.where(known,ref,-1).astype('i4')
            def grade(tape,gap_array,ff,ss,requests,lat=0):
                if not np.array_equal(ff,f) or not np.array_equal(ss,side):raise ValueError('H06R native calibration population changed')
                cash,ok,exit=R['grade'](tape,gap_array,ff,ss,requests,lat)
                ok=ok&eligible&(exit<=end)&(valid if book==0 else True)
                # Missing reference observations never become known zero cash.
                ok &= (requests!=ref)|known
                return np.where(ok,-cash if book==2 else cash,0),ok,exit
            if cycle==1:
                fn=original_defs(D/'research.py',('calibrate',),(),dict(R,grade=grade))['calibrate']
                calibration=partial(fn,q,gap,f,side,ref,h['data'],days,split//DAY)
            else:
                fn=original_defs(E/'sequential.py',('calibration',),(),dict(U,R=SimpleNamespace(**dict(R,grade=grade))))['calibration']
                calibration=partial(fn,q,f,side,ref,h['data'],days,split//DAY)
        return dict(fits=bindings,calibration=calibration,fit_rows=int(fit.sum()),calibration_rows=int(cal.sum()),calibration_evidence=evidence,split_ms=split,recipient=key[0][:2],teacher=h['teacher'],fit_called=False,training_eligible=False)
    def grid_plan(self,key):
        if self.grid is None:self.grid=GridReceiver(self.front);self.grid.connect()
        split=self.original.split('4A',CONFIGS[0]);a=self.grid.deferred(key,self.decision_ms,split);cal=self.grid.calibration_arguments(key,self.decision_ms,split)
        # GridReceiver's original fit mask applies the source 30s embargo.
        # Native teacher maturity must also precede the same partition.
        ps=[p for p in self.grid.lanes[key]['packets'] if self.front.q['t'][p['meta']['ready']]<self.decision_ms]
        mask=a['mask']&np.asarray([self.front.q['t'][p['meta']['ready']]<split for p in ps],bool)
        funcs=source_functions(a['reference_value'],a['reference_known']);d=a['data']
        a['fits']={mode:partial(funcs['fit'],d,mask,mode) for mode in MODES};a['memory']=partial(funcs['memfit'],d,mask,a['reference_value'],a['reference_known']);a['mask']=ro(mask)
        return dict(a,calibration=cal,fit_rows=int(mask.sum()),calibration_rows=len(cal['packets']),split_ms=split,training_eligible=False,fit_called=False)

class H06RPrior:
    def __init__(self,output,raw_root,month,cutoff):
        self.month=int(month);self.cutoff=int(cutoff);self.ref=CommittedHistory.find(output,raw_root,month-1,'h06r_cycles_grid_native_history','h06r_cycles_grid_native',cutoff) if month>1 else None
        tape=Path(raw_root)/f'month{month-1:02}.bin';self.tape=tape if month>1 and tape.is_file() else None
    @lru_cache(maxsize=1)
    def original(self):
        if self.tape is None:raise FileNotFoundError('original H06R prior tape unavailable')
        return OriginalFolds(self.tape,self.month)
    @lru_cache(maxsize=1)
    def native(self):
        if self.ref is None:raise FileNotFoundError('committed complete H06R prior unavailable')
        return NativeFolds(reopen(self.ref.path,self.ref.tape,self.ref.sha256,self.cutoff),self.original(),self.cutoff)
    def cycle_plan(self,cycle,key,config):return self.native().cycle(cycle,key,config)
    def grid_plan(self,key):return self.native().grid_plan(key)
    def attach(self,front,grid=None):
        keys=[ast.literal_eval(x['key']) for x in front.lane_map]
        front.prior_history=self;front.original_reference_folds={}
        front.prior_recipient_origins={k:{(cycle,config):partial(self.cycle_plan,cycle,k,config) for cycle in (1,2,3) for config in (CONFIGS if cycle==3 else CONFIGS[:3])} for k in keys}
        if self.month>1:
            front.original_reference_folds={(cycle,c):partial(self.source_fold,cycle,c) for cycle in (1,2,3) for c in (CONFIGS if cycle==3 else CONFIGS[:3])}
        if grid is not None:
            grid.prior_history=self;grid.prior_recipient_origins={k:partial(self.grid_plan,k) for k in keys};grid.original_reference_fold=self.source_grid
        return dict(prior_month=self.month-1 if self.month>1 else None,original_prior_available=self.tape is not None,complete_native_prior_available=self.ref is not None,recipient_origins=len(keys),cycle_prior_interfaces=sum(map(len,front.prior_recipient_origins.values())),grid_prior_interfaces=len(keys) if grid is not None else 0,original_reference_interfaces=len(front.original_reference_folds)+(grid is not None and self.month>1),fit_called=False,authority_changed=False)
    def source_fold(self,cycle,config):return self.original().fit(cycle,config)
    def source_grid(self):return self.original().grid_fit()
