"""Independent matured path sequences and native paired reserve reference support.
Never credit virtual cash to Actual; never fit or change authority."""
from dataclasses import dataclass
from collections import Counter,defaultdict
from types import FunctionType
import ast
import numpy as np
import pandas as pd
from plerci_capital_connection import HISTORY,cash,ro,W,ActualChain
from plerci_reserve_connection import T,V,PM,qload

@dataclass(frozen=True)
class Evidence:
    month:int
    trade:int
    book:int
    side:int
    fill_ms:int
    exit_ms:int
    ready_ms:int
    ready_ord:int
    signed:int

class DirectionalSequence:
    def __init__(self,rows,book):
        self.rows=tuple(rows);self.t=ro(np.array([r.ready_ms for r in rows],'i8'));self.c=ro(np.array([r.signed for r in rows],'i8'));self.obj=ro(-self.c if book==2 else self.c.copy())
        self.state=ro(HISTORY(self.c));self.ostate=ro(HISTORY(self.obj));self.total=ro(np.r_[0,np.cumsum(self.c)]);self.ototal=ro(np.r_[0,np.cumsum(self.obj)])
    def observe(self,ms):
        k=int(np.searchsorted(self.t,ms,'left'))
        return dict(count=k,signed_state=int(self.state[k]),objective_state=int(self.ostate[k]),signed_path_sum=int(self.total[k]),objective_path_sum=int(self.ototal[k]),provenance='matured-directional-path-evidence-not-account-collateral')
    def teacher(self,cut):
        n=int(np.searchsorted(self.t,cut,'left'));k=max(0,n-2)
        def next3(c):
            v=np.column_stack((c[:k],c[1:k+1],c[2:k+2])) if k else np.empty((0,3),'i8');sg=np.where(v>0,2,np.where(v<0,1,0));return ro(sg@np.array([9,3,1])),ro(np.maximum(0,-np.cumsum(v,axis=1).min(1))/100.)
        lab,dd=next3(self.c);ol,od=next3(self.obj)
        return dict(state=self.state[:k],label=lab,drawdown=dd,objective_state=self.ostate[:k],objective_label=ol,objective_drawdown=od,ready_ms=self.t[2:n],unresolved_tail=n+1-k,starvation=None,domain='directional-path-sequence-not-account-daily-reset')

class BookFeedback:
    def __init__(self,frontier,prior=()):
        self.frontier=frontier;self.q=q=frontier.q;self.month=frontier.month;self.records={};self.paths={};self.lanes={};self.rejected=Counter()
        def insert(r):
            k=(r.month,r.trade,r.book,r.side)
            if k in self.records:raise ValueError('duplicate source identity')
            self.records[k]=r
        for r in prior:
            if not isinstance(r,Evidence) or r.month>=self.month or r.ready_ms>=q['t'][0]:raise ValueError('prior must be earlier matured evidence')
            insert(r)
        for i,r in enumerate(frontier.records):
            tid,b,s=map(int,r['identity']);f,e,ready=map(int,(r['fill'],r['exit'],r['ready']))
            if not 0<=f<e<ready<len(q):self.rejected['endpoint']+=1;continue
            if q['t'][e]-q['t'][f]>=30000 or frontier.gap[f]!=frontier.gap[e]:self.rejected['clock_gap']+=1;continue
            v=int(cash(q,f,e,s));assert v==int(r['cash'])
            p=Evidence(self.month,tid,b,s,int(q['t'][f]),int(q['t'][e]),int(q['t'][ready]),ready,v);insert(p);self.paths[i]=p
        self.streams={(b,s):DirectionalSequence(sorted((r for r in self.records.values() if (r.book,r.side)==(b,s)),key=lambda r:(r.ready_ms,r.month,r.ready_ord,r.trade)),b) for b in range(3) for s in range(2)}
        for l in frontier.lane_map:self.lanes[ast.literal_eval(l['key'])]=(tuple(l['teacher']),tuple(l['paths']))
    def read(self,key,ms):return self.streams[self.lanes[key][0]].observe(int(ms))
    def teacher(self,key,ms):return self.streams[self.lanes[key][0]].teacher(int(ms))
    def export(self,cut):return tuple(r for r in self.records.values() if r.ready_ms<int(cut))
    def connect(self):
        c=Counter();by=defaultdict(Counter);q=self.q
        for k,(bs,ids) in self.lanes.items():
            stream=self.streams[bs];t=self.teacher(k,int(q['t'][-1])+1);c['known_teacher_deliveries']+=len(t['label']);by[bs[0]]['known_teacher_deliveries']+=len(t['label'])
            for i in ids:
                r=self.frontier.records[i];f,ready=int(r['fill']),int(r['ready']);a=self.read(k,q['t'][f]);z=self.read(k,q['t'][ready]);assert a['count']<=z['count'];c['entry_reads']+=1;c['maturity_reads']+=1;c['nonempty_entry_reads']+=bool(a['count']);by[bs[0]]['path_deliveries']+=1
                if i in self.paths:
                    p=self.paths[i];assert p not in stream.rows[:z['count']];c['premature_read_rejections']+=1
        return dict(c,unique_records=len(self.records),recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),unique_streams={str(k):len(v.rows) for k,v in self.streams.items()},unique_known_labels=sum(len(s.teacher(int(q['t'][-1])+1)['label']) for s in self.streams.values()),by_book={str(k):dict(v) for k,v in by.items()},censored=dict(self.rejected),fit_called=False,authority_changed=False,scope='matured directional paths, not whole-account daily teachers')

class NativeBranchSupport:
    """Earlier genuine isolated native-account branches as a separate reference
    index. Original geometric/conditional formulas, no independent book claims."""
    ORIGIN='isolated-native-paired-account-reference'
    def __init__(self,natural,stress,month,cutoff):
        self.month=month;self.cutoff=cutoff;a=pd.concat([natural.assign(scenario='natural'),stress.assign(scenario='stress')],ignore_index=True)
        assert (a.evidence_origin==self.ORIGIN).all() and (a.maturity>=a.ms).all()
        a=a[(a.month<month)&(a.maturity<cutoff)].copy();a['group']=a.month*1000000+a.first_id;a['day']=a.ms//86400000
        a['rescue']=((a.base_parent_cliff==1)&(a.alt_parent_cliff==0)).astype(float);a['harm']=((a.base_parent_cliff==0)&(a.alt_parent_cliff==1)).astype(float);a['cash']=a.d_net;a['reserve']=a.d_parent_reserve;a['equity']=a.d_min_equity;a['late']=a.d_late;a['negative']=a.d_negative;a['utility']=T.util(a.alt_terminal_reserve)-T.util(a.base_terminal_reserve);a['deficit']=a.d_chain_deficit;a['balance']=a.rescue-a.harm
        self.support=a;self.models={};self.conditional=None
        for act in (1,2):
            for s in (0,1):
                b=a[(a.act==act)&(a.x0==s)]
                if len(b)<16:continue
                for v in ('capital','structure'):self.models[v,act,s]=T.Analog(b,v)
                for v in ('transport','transport_local'):self.models[v,act,s]=V.Transport(b,v)
        if len(a):
            def read(name):return a if name=='stress_enriched.csv' else a.iloc[:0]
            self.conditional=PM.Conditional.__new__(PM.Conditional);init=FunctionType(PM.Conditional.__init__.__code__,dict(PM.Conditional.__init__.__globals__,read_support=read),'__init__');init(self.conditional,month);assert self.conditional.n==len(a)
    @classmethod
    def saved(cls,month,cut):return cls(pd.read_csv(W/'plerci_native_natural_with_veto.csv'),pd.read_csv(W/'plerci_native_stress_with_veto.csv'),month,cut)
    def query(self,x,act,ms):
        if ms<self.cutoff:raise ValueError('query before support cutoff')
        out={};dec={};df=pd.DataFrame([x],columns=[f'x{i}' for i in range(60)])
        for v in ('capital','structure','transport','transport_local'):
            m=self.models.get((v,act,int(x[0])))
            if m is not None:out[v]=ro(m.predict(df)[0]);dec[v]=bool(T.gate(out[v][None])[0])
        if self.conditional is not None:
            p=self.conditional.predict(x,act)
            if p is not None:out['conditional']=ro(p);dec['policy']=bool(PM.Conditional.gate(p));dec['sequence']=bool(PM.Conditional.gate(p,True))
        # Original native.cpp returns +infinity standard errors for one day.
        # Preserve that missing uncertainty, not a synthetic finite estimate.
        for name,v in out.items():
            assert not np.isnan(v).any()
            if name=='conditional':assert np.isfinite(v).all()
            else:
                assert np.isfinite(v[:10]).all() and np.isfinite(v[20:]).all()
                if not np.isfinite(v[10:20]).all():assert v[21]==1 and np.isposinf(v[10:20]).all() and not dec[name]
        return dict(forecast=out,decisions=dec,provenance=self.ORIGIN)
    def attach(self,reserve):
        self.references={i:self.query(v,2 if v[41] else 1,int(m[10])) for i,(m,v,_,_) in reserve.packets.items()};self.recipient_references={k:tuple((i,self.references[i]) for i,_,_,_ in rows) for k,rows in reserve.lanes.items()}
        return dict(events=len(self.references),forecast_events=sum(bool(x['forecast']) for x in self.references.values()),recipient_deliveries=sum(map(len,self.recipient_references.values())),recipient_lanes=len(self.recipient_references),prior_rows=len(self.support),fit_called=False,authority_changed=False)

# Preserve the original account-table estimator body as a deferred callable.
# Its source computes the 108 x 28 probabilities and 5% downside ES with the
# original 100-observation shrinkage. No estimator is executed during assembly.
def original_account_table_estimator():
    import inspect
    p=W/'original_plerci/plerci_seq/chain_replay.py'
    fn=next(x for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='train_table')
    # AST statements following the cohort loop, before I/O.
    body=fn.body;start=next(i for i,x in enumerate(body) if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='key')
    stop=next(i for i,x in enumerate(body[start:],start) if isinstance(x,ast.Assert) and 'tab' in ast.unparse(x))
    code=ast.FunctionDef(name='estimate_original_chain_table',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=k) for k in ('m','all_key','all_label','all_dd','all_starve')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=body[start:stop]+[ast.Return(value=ast.Tuple(elts=[ast.Name(id=k,ctx=ast.Load()) for k in ('tab','probs','rows')],ctx=ast.Load()))],decorator_list=[],returns=None,type_comment=None)
    ns={'np':np};exec(compile(ast.fix_missing_locations(ast.Module(body=[code],type_ignores=[])),str(p),'exec'),ns);return ns['estimate_original_chain_table']
ORIGINAL_TABLE_ESTIMATOR=original_account_table_estimator()

def bind_complete_account_table(month,cohorts,cutoff):
    """Only real complete $100 daily-reset cohorts may supply original labels.
    Distinct native account histories, never per-side virtual path sums.
    The return is a deferred call; it does not execute the original fit.
    """
    from inspect import signature
    if not cohorts:raise ValueError('complete daily cohorts required')
    keys=[];labels=[];dds=[];starves=[];seen=set()
    for c in cohorts:
        if not c['complete_day'] or c['account_start_cents']!=10000 or c['coverage_ms']>=cutoff or c['day'] in seen:raise ValueError('invalid original daily cohort or maturity')
        if c['account_domain']!='actual-native-daily-reset':raise ValueError('virtual path histories are not account teachers')
        seen.add(c['day']);z=ActualChain.daily_teacher(c['q'],c['anchors'],c['out'],coverage_ms=c['coverage_ms'],complete_day=True,account_start_cents=10000)
        keys.append(z['state']);labels.append(z['next_three']);dds.append(z['drawdown']);starves.append(z['starvation'])
    return signature(ORIGINAL_TABLE_ESTIMATOR).bind(month,keys,labels,dds,starves)

# Attach source-specific observations at the original capital receiver's causal
# event coordinates, without substituting them for the original account context.
def attach_capital_feedback(feedback,capital):
    cache={};dest={};n=0
    for k,ln in capital.lanes.items():
        bs=tuple(ln['teacher']);stream=feedback.streams[bs];rows=[]
        for packet in ln['paths']:
            p=packet['p'];r=p['record'];id=tuple(r['identity']);assert id[1:]==bs
            if id not in cache:
                js=np.r_[int(r['fill'])-1,p['j']].astype('i8');assert (js>=0).all() and (js<len(feedback.q)).all()
                cache[id]=tuple(stream.observe(int(feedback.q['t'][j])) for j in js)
            rows.append((id,cache[id]));n+=len(cache[id])
        dest[k]=tuple(rows)
    capital.longitudinal_feedback=feedback;capital.longitudinal_event_contexts=dest;capital.original_account_table_arguments=bind_complete_account_table
    return dict(unique_paths=len(cache),recipient_origins=len(dest),event_context_deliveries=n)
