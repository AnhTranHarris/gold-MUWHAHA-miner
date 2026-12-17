"""PLERCI28–39 source-exact frozen references and maturity-filtered native recipients.
All historical support is Actual-origin research evidence. No virtual account balances,
independent book outcome labels, policy authority, model fit or recalibration are inferred.
"""
from pathlib import Path
from types import SimpleNamespace, FunctionType
from collections import Counter, defaultdict
import ast, ctypes as C, hashlib, importlib.util, json, os, sys
from inspect import signature
from dataclasses import dataclass
import numpy as np
import pandas as pd
import lightgbm as lgb
from v12_book_inputs import api,ptr,ro,P,I,L
from r99_r61_ordinary_consumers import LANES
from plerci_branch_release_connection import R as RELEASE, RDIR
W=Path(__file__).resolve().parent; BASEDIR=W/'original_plerci'; D=BASEDIR/'cold_start'; TD=BASEDIR/'transport'; ID=BASEDIR/'integrated_reserve'
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); RAW=Path(os.getenv('TL_QUOTE_ROOT',str(W.parent/'tl_range05_scratch/raw')))

def defs(path,fn=(),cl=(),constants=(),env=None):
    tree=ast.parse(path.read_text()); selected=[n for n in tree.body if (isinstance(n,ast.FunctionDef) and n.name in fn) or (isinstance(n,ast.ClassDef) and n.name in cl) or (isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in constants)]
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(path),'exec'),env);return env

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

# Namespaced original modules. Avoid changing sys.path or leaking the generic
# 'study' module into other inherited mechanisms.
T=module('_tl_plerci_reserve_study',TD/'study.py'); old=sys.modules.get('study');sys.modules['study']=T
try: V=module('_tl_plerci_reserve_transport',TD/'transport.py')
finally:
    if old is None:sys.modules.pop('study',None)
    else:sys.modules['study']=old
V.A=TD/'missing_full_support' # original compact reader fallback
PM=module('_tl_plerci_reserve_policy',ID/'policy_model.py');PM.ROOT=ID/'missing_full_support'
INTEGRATED=defs(ID/'integrated_transport.py',cl=('RuntimeTransport',),env=dict(np=np,pd=pd,T=V,load=T.load))
REG=[f'x{i}' for i in range(45,60)]; BASE=[f'x{i}' for i in RELEASE['IDX']]; ALL=BASE+REG; SOURCE=[f'x{i}' for i in [0,1,2,3,4,5,6,12,27]]+REG
LIB=C.CDLL(str(D/'stream_regime.so'));LIB.regime_batch.argtypes=[P,P,P,I,P];LIB.regime_batch.restype=None
NS=C.CDLL(str(D/'native_score.so'));NS.score_heads.argtypes=[P]*6+[I,P];NS.score_heads.restype=None
PINS={Path(p).name:h for h,p in (line.split() for line in (D/'RAW_QUOTES.sha256').read_text().splitlines())}
_qcache={};_ecache={}
def qload(m):
    if m not in _qcache:
        path=RAW/f'month{m:02}.bin';
        if not path.exists():raise FileNotFoundError(f'Original quote tape absent: {path}')
        assert hashlib.file_digest(path.open('rb'),'sha256').hexdigest()==PINS[path.name],path
        _qcache[m]=np.memmap(path,QT,'r')
    return _qcache[m]

def enrich(m,stress=False):
    key=(m,stress)
    if key not in _ecache:
        path=D/'stress_branches.csv' if stress else D/'branches_02.csv' if m==2 else RDIR/f'wide_branches_{m:02}.csv'
        a=pd.read_csv(path);q=qload(m);j=np.ascontiguousarray(a.ord,'i4');s=np.ascontiguousarray(a.x0,'i1');assert np.array_equal(q['t'][j],a.ms.to_numpy()),path
        assert np.all(a.maturity>=a.ms),path
        v=np.empty((len(a),15),'f8');LIB.regime_batch(ptr(q),ptr(j),ptr(s),len(a),ptr(v));a[REG]=v;_ecache[key]=a
    return _ecache[key].copy()

# Original frozen formulas and head loading; no fitting functions are executed.
N=defs(D/'predict.py',fn=('data','fit_head','predict_heads','load_heads'),cl=('Predictor',),constants=('CORE','TH','DIST','HEADS','BIN','PARAM'),env=dict(np=np,pd=pd,lgb=lgb,json=json,D=D,BASE=BASE,ALL=ALL,SOURCE=SOURCE,enrich=enrich,util=RELEASE['util'],Capital=RELEASE['Capital'],R=SimpleNamespace(qload=qload)))
N=defs(D/'replay.py',cl=('Flat','Fast'),env=dict(N,NS=NS))
N=defs(D/'joint.py',fn=('labels',),cl=('Joint',),constants=('JH','JB'),env=N)

class ColdReference:
    """Original PLERCI28–31 frozen banks and historical prior-day state.
    Populate the original evaluator's fields without its research-run/QC initializer.
    """
    def __init__(self,m):
        self.m=m;self.j=N['Joint'].__new__(N['Joint']);j=self.j;N['Predictor'].__init__(j,m)
        j.flat={k:N['Flat'](v,N['CORE'] if k[1]=='base' else N['HEADS'],N['BIN']) for k,v in j.models.items()};j.sf=N['Flat'](j.source,['recovery','loss'],{'recovery','loss'})
        if j.parent is not None:
            j.pflat={a:N['Flat'](v[0],RELEASE['K'],{'rescue','harm','alt_cliff','base_cliff'}) for a,v in j.parent.models.items()};j.dflat={a:N['Flat'](v[0],RELEASE['H'],set()) for a,v in j.parent.direct.models.items()}
        j.jflat={};j.jheads={};j.jmean={}
        for kind,arms in json.loads((D/f'joint{m:02}.json').read_text()).items():
            for act,v in arms.items():
                k=(kind,int(act));h=N['load_heads'](v['heads'],N['JH']);j.jheads[k]=h;j.jflat[k]=N['Flat'](h,N['JH'],N['JB']);j.jmean[k]=np.array(v['mean'])
        self.day=None;self.current=N['data'](m);self.cutoff=int(qload(m)['t'][0]);self.prior_rows=len(j.tr)
        assert len(j.tr) and j.tr.maturity.max()<self.cutoff
    def query(self,x,act,ms):
        j=self.j;day=int(ms)//86400000
        if day!=self.day:j.configure_day(day,self.current);self.day=day
        forecasts={}
        for k in ('base','regime'):
            if (act,k) in j.models:forecasts[k]=j.predict(act,x[j.bidx if k=='base' else j.aidx].astype('f4')[None],k)[0]
        forecasts['source']=j.sf(x[j.sidx].astype('f4'))
        for k in ('joint_natural','joint_stress'):
            if (k,act) in j.jflat:forecasts[k]=j.jflat[k,act](x[j.aidx].astype('f4'))
        # Parent priority preserved in original choose. These are reference requests only.
        decisions={k:int(j.choose(act,x,k)) for k in ('base','regime','distribution','source','adaptive','joint_natural','joint_stress')}
        return forecasts,decisions

class ReserveReference:
    """Original 32–35 and 36–39 distinct support views; strictly matured sources."""
    def __init__(self,m):
        self.m=m;self.cut=int(pd.Timestamp(f'2026-{m:02}-01',tz='UTC').timestamp()*1000)
        self.history=pd.concat([T.load(T.A/f'enriched_{k:02}.csv') for k in range(2,min(m,6))]+[T.load(T.A/'stress_enriched.csv')],ignore_index=True)
        self.history=self.history[self.history.maturity<self.cut];assert len(self.history) and self.history.maturity.max()<self.cut
        self.analog={};self.day=None;self.day_models={};self.current=T.load(T.A/f'enriched_{m:02}.csv')
        for view in ('capital','structure'):
            for act in (1,2):
                for side in (0,1):
                    a=self.history[(self.history.act==act)&(self.history.x0==side)]
                    if len(a)>=16:self.analog[view,act,side]=T.Analog(a,view)
        self.transport={v:INTEGRATED['RuntimeTransport'](m,v) for v in ('transport','transport_local')}
        self.conditional=PM.Conditional(m)
    def query(self,x,act,ms):
        sd=int(x[0]);day=int(ms)//86400000
        if day!=self.day:
            # Exact original study prior-day eligibility (same month, completed earlier days).
            h=self.current[(self.current.day<day)&(self.current.maturity<day*86400000)];self.day_models={}
            if h.group.nunique()>=32:
                for a in (1,2):
                    for s in (0,1):
                        b=h[(h.act==a)&(h.x0==s)]
                        if len(b)>=16:self.day_models[a,s]=T.Analog(b,'capital')
            self.day=day
        f={};df=pd.DataFrame([x],columns=[f'x{i}' for i in range(60)])
        for view in ('capital','structure'):
            model=self.analog.get((view,act,sd));
            if model is not None:f[view]=model.predict(df)[0]
        if (act,sd) in self.day_models:f['prior_day']=self.day_models[act,sd].predict(df)[0]
        for view,model in self.transport.items():
            p=model.predict(x,act)
            if p is not None:f[view]=p
        p=self.conditional.predict(x,act)
        if p is not None:f['conditional']=p
        def gate(k,unc=False):return k in f and bool(T.gate(f[k][None],unc)[0])
        d={'capital_analog':gate('capital'),'cooperative_views':gate('capital') and gate('structure'),'day_uncertainty':gate('capital',True) and gate('structure',True),'matured_adaptive':gate('capital',True) and gate('prior_day',True),'transport':gate('transport'),'transport_local':gate('transport_local'),'transport_consensus':gate('transport') and gate('transport_local'),'transport_uncertainty':gate('transport',True) and gate('transport_local',True),'policy':PM.Conditional.gate(p),'sequence':PM.Conditional.gate(p,True)}
        return f,d

@dataclass(frozen=True)
class ReserveHeadBinding:
    function: object
    arguments: object
    evidence_origin: str


def paired_teacher_arguments(natural,stress,cutoff,output_dir,*,evidence_origin):
    """Exact original cold-start learner argument construction. The input must be
    a matched, independently supplied whole-account paired branch population.
    No journal row or single trade is promoted into an account teacher here.
    Frozen source-reference populations are explicitly tagged as such.
    """
    if not evidence_origin:raise ValueError('explicit evidence origin required')
    output_dir=Path(output_dir);out={};counts={}
    for data in (natural,stress):
        assert np.all(data.maturity>=data.ms)
    natural=natural[natural.maturity<cutoff].copy();stress=stress[stress.maturity<cutoff].copy()
    def derive(a):
        # Source-exact label computation, with the caller's independently paired
        # account rows substituted only for the original enrich() data provider.
        fn=N['data'];env=dict(fn.__globals__,enrich=lambda m:a.copy());return FunctionType(fn.__code__,env,fn.__name__)(0)
    natural=derive(natural);stress=N['labels'](stress)
    def bind(a,X,heads,binary,tag):
        w=1/a.groupby('group').group.transform('size').to_numpy();w/=w.mean();xx=ro(a[X].to_numpy('f4'))
        for h in heads:
            y=ro(a[h].to_numpy('f8'));p=output_dir/f'{tag}_{h}.txt'
            args=signature(N['fit_head']).bind(xx,y,ro(w),p,h in binary)
            out[tag,h]=ReserveHeadBinding(N['fit_head'],args,evidence_origin)
        counts[tag]=len(a)
    for act in (1,2):
        a=natural[natural.act==act]
        if len(a):
            for v,x,heads in [('base',BASE,N['CORE']),('regime',ALL,N['HEADS'])]:bind(a,x,heads,N['BIN'],f'{v}_{act}')
    natural=N['labels'](natural)
    for kind,b in [('joint_natural',natural),('joint_stress',pd.concat([natural,stress],ignore_index=True))]:
        b=b[b.maturity<cutoff]
        for act in (1,2):
            a=b[b.act==act]
            if len(a):bind(a,ALL,N['JH'],N['JB'],f'{kind}_{act}')
    return out,counts


def historical_teacher_arguments(month):
    """Matured original source reference, never an independent book label."""
    cut=int(qload(month)['t'][0]);natural=pd.concat([enrich(k) for k in range(2,month)],ignore_index=True)
    return paired_teacher_arguments(natural,enrich(2,True),cut,W/'deferred_reserve_models'/f'm{month:02}'/'source',evidence_origin='original-paired-account-source-reference')

class ReserveReceiver:
    def __init__(self,lib,h,q,month):
        self.lib,self.h,self.q,self.month=lib,h,q,month;self.packets={};self.lanes={};self.unavailable=[];self.cold=None;self.reserve=None;self.source_teacher_bindings={};self.source_teacher_counts={};self.book_teacher_bindings={}
        # Original source banks are only present for Mar–May; no invented fallback.
        if month not in (3,4,5):self.unavailable.append('No original PLERCI28–39 source bank for this month');return
        try:
            self.cold=ColdReference(month)
            self.source_teacher_bindings,self.source_teacher_counts=historical_teacher_arguments(month)
        except FileNotFoundError as ex:self.unavailable.append(str(ex))
        try:self.reserve=ReserveReference(month)
        except FileNotFoundError as ex:self.unavailable.append(str(ex))
    def bind_independent_teacher(self,book,side,natural,stress,cutoff,*,evidence_origin):
        """Attach an externally supplied independently paired book population only.
        Ledger provenance must be explicitly provided by the upstream account-branch runner;
        no source reference or copied Actual cash may substitute for a virtual account.
        """
        if (book,side) not in tuple((b,s) for b in range(3) for s in range(2)):raise ValueError('invalid specialist')
        for rows in (natural,stress):
            if not {'book','side','evidence_origin'}.issubset(rows.columns):raise ValueError('missing independent account provenance')
            if not ((rows.book==book)&(rows.side==side)&(rows.evidence_origin==evidence_origin)&(rows.x0==side)).all():raise ValueError('book/side provenance mismatch')
        if not evidence_origin or evidence_origin.startswith('original-'):raise ValueError('source reference is not a native teacher')
        key=(book,side);self.book_teacher_bindings[key]=paired_teacher_arguments(natural,stress,cutoff,W/'deferred_reserve_models'/f'm{self.month:02}'/f'book{book}_side{side}',evidence_origin=evidence_origin)
        return self.book_teacher_bindings[key]
    def connect(self,cutoff):
        if not self.cold and not self.reserve:return dict(unavailable=self.unavailable,fit_called=False,authority_changed=False)
        lib,h=self.lib,self.h;rd=api(lib,'hg_plerci_read',[P,I,L,P,P]);cnt=api(lib,'hg_plerci_count',[P]);peer=api(lib,'hg_plerci_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);lr=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);m=np.empty(12,'i8');v=np.empty(60,'f8');rows=[];byid=defaultdict(list);deliver=Counter();fore=Counter();requests=Counter()
        for i in range(cnt(h)):
            if rd(h,i,cutoff,ptr(m),ptr(v)) and m[0]==6:
                assert m[11]==60 and v[0]==m[3] and np.isfinite(v).all() and v[41] in (0,1) and int(self.q['t'][m[4]])==m[10]
                rows.append((i,ro(m),ro(v)))
        # Chronological original prior-day memory. No book-specific account state guessed.
        for i,m,v in sorted(rows,key=lambda t:(t[1][10],t[1][4],t[0])):
            act=2 if v[41] else 1;f={};d={}
            for name,model in [('cold',self.cold),('reserve',self.reserve)]:
                if model is not None:
                    p,r=model.query(v,act,int(m[10]));f.update({name+'_'+k:ro(np.asarray(y)) for k,y in p.items()});d.update({name+'_'+k:int(z) for k,z in r.items()})
            assert all(np.isfinite(a).all() for a in f.values());fore.update(f.keys());requests.update(k for k,z in d.items() if z)
            self.packets[i]=(m,v,f,d);byid[int(m[1])].append(i)
        lm=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4');pm=np.empty(26,'i8');pv=np.empty(60,'f8')
        for key in LANES:
            for k in range(lc(h,*key)):
                args=(h,*key,k)
                if not lr(*args,cutoff,ptr(lm),ptr(hist),ptr(path),ptr(r1)):continue
                for i in byid.get(int(lm[0]),()):
                    if not peer(*args,i,cutoff,ptr(pm),ptr(pv)):continue
                    m,v,f,d=self.packets[i];assert np.array_equal(m,pm[:12]) and np.array_equal(lm,pm[12:]) and np.array_equal(v,pv)
                    self.lanes.setdefault(key,[]).append((i,ro(lm),f,d));deliver[key[0]]+=1
        return dict(native_release_events=len(rows),recipient_lanes=len(self.lanes),deliveries_by_book=dict(deliver),forecast_counts=dict(fore),reference_requests=dict(requests),cold_prior_rows=self.cold.prior_rows if self.cold else 0,reserve_prior_rows=len(self.reserve.history) if self.reserve else 0,unavailable=self.unavailable,source_reference_deferred_heads=len(self.source_teacher_bindings),source_teacher_rows=self.source_teacher_counts,independent_native_account_teachers=len(self.book_teacher_bindings),fit_called=False,authority_changed=False)
