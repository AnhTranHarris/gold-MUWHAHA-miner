"""PLERCI16–19 account-episode context and original deferred teacher contracts.
The archived independently reset policy episodes remain research references.
No shadow account cash is posted to the live Actual book. No training/authority.
"""
from pathlib import Path
from types import SimpleNamespace
from functools import partial
import ast,json,hashlib
import numpy as np
import pandas as pd
import lightgbm as lgb
from h04_pretraining import original_defs
from hft02_03_connection import DeferredCall
W=Path(__file__).resolve().parent; D=W/'original_plerci/episode'; ROOT=W/'original_plerci'; RAW=W.parent/'tl_range05_scratch/raw'; QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);PINS={int(Path(p).stem[-2:]):h for h,p in (line.split() for line in (D/'RAW_QUOTES.sha256').read_text().splitlines())}
# Reuse exact original methods without importing scratch-dependent fitting/replay scripts.
env=original_defs(D/'predict.py',('labels','loadmodels','infer','select'),('ARMS','METRICS','KEY','HEADS'),dict(np=np,pd=pd,lgb=lgb,json=json,D=D))
ARMS=env['ARMS'];HEADS=env['HEADS'];FEATURES=[f'x{i}' for i in range(35)]+['horizon']
method=next(n for x in ast.parse((D/'episode.py').read_text()).body if isinstance(x,ast.ClassDef) and x.name=='Replay' for n in x.body if isinstance(n,ast.FunctionDef) and n.name=='features');_g=dict(np=np);exec(compile(ast.Module(body=[method],type_ignores=[]),str(D/'episode.py'),'exec'),_g);original_features=_g['features']
BASE=dict(verbosity=-1,num_threads=3,num_leaves=8,min_data_in_leaf=30,learning_rate=.06,lambda_l2=8,force_col_wise=True,deterministic=True,seed=42,max_bin=63)
def source_buffer(m):
    # Original PLERCI-next buffer inherits the original shock calibration.
    return float(pd.read_csv(ROOT/'plerci'/f'shock_cal_{m:02}.csv').iloc[0].gap_buffer)
def qload(m):
    p=RAW/f'month{m:02}.bin'
    if not p.exists():raise FileNotFoundError(f'original quote month {m:02} not mounted')
    with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==PINS[m]
    return np.memmap(p,QT,'r')
class _SourceNP:
    """Supply the exact inherited scalar from the source calibration file,
    instead of reconstructing a missing scratch nextNN.npz archive."""
    def __getattr__(self,name):return getattr(np,name)
    def load(self,path,*a,**kw):
        p=Path(path)
        if p.parent==Path('/source-buffer'):return {'gap_buffer':source_buffer(int(p.stem[-2:]))}
        return np.load(path,*a,**kw)
# The original labels() executes unchanged, with only the original source
# data-provider path mapped to the current workspace.
env.update(np=_SourceNP(),R=SimpleNamespace(qload=qload,PARENT=Path('/source-buffer')))

def historical_teacher(month):
    d,raw=env['labels'](month);assert d['n'].eq(4).all() and d[FEATURES+HEADS].notna().all().all();return d,raw

def archived_teacher(month):
    """Already computed original source labels. Both short/wide exports include
    outcomes; wide contains both horizons. They are source research only."""
    p=D/f'pred_wide_{month:02}.csv';d=pd.read_csv(p);assert d['n'].eq(4).all() and not d.duplicated(['month','start','horizon','arm']).any();return d

def fit_arguments(data,frontier_ms,kind,*,origin):
    """Exact original hurdle/support and inverse-start weighting. Separate
    bindings per arm; callers must retain the actual source of the episode rows.
    This routine constructs lazy LightGBM datasets and never invokes fitting."""
    if kind not in ('short','wide'):raise ValueError(kind)
    if origin not in ('original-account-research','actual-account','profit-account-simulation','loss-account-simulation'):raise ValueError(origin)
    t=data[data.maturity<frontier_ms].copy()
    if kind=='short':t=t[t.horizon==120000]
    out={}
    for arm in ARMS:
        a=t[t.arm==arm].copy()
        if not len(a):continue
        X=a[FEATURES].to_numpy('f4');w=(1/a.groupby(['month','start']).start.transform('size')).to_numpy();active=a.changed.to_numpy(bool);store={}
        if kind=='wide' and active.any() and not active.all():store['active']=DeferredCall.bind(partial(lgb.train,num_boost_round=24),dict(BASE,objective='binary'),lgb.Dataset(X,label=active.astype(int),weight=w),prior_role=origin)
        for head in HEADS:
            y=a[head].to_numpy();ok=active if kind=='wide' else np.ones(len(y),bool)
            if ok.sum()<30 or np.std(y[ok])<1e-12:store[head]={'constant':float(np.average(y[ok],weights=w[ok])) if ok.any() else 0.,'origin':origin}
            else:store[head]=DeferredCall.bind(partial(lgb.train,num_boost_round=32),dict(BASE,objective='regression'),lgb.Dataset(X[ok],label=y[ok],weight=w[ok]),prior_role=origin)
        out[arm]=store
    return out

class EpisodeBank:
    def __init__(self,month):
        self.month=month;self.banks={}
        for kind in ('short','wide'):
            if (D/f'{kind}_{month:02}_models.json').exists():self.banks[kind]=env['loadmodels'](month,kind)
    def infer(self,kind,X,horizon):
        # Source original infer() uses a bank loaded per call. Reuse same bank in
        # a copied function global namespace, preserving exact original code.
        if kind not in self.banks:return None
        from types import FunctionType
        fn=env['infer'];g=dict(fn.__globals__);g['loadmodels']=lambda m,k:self.banks[k];fn=FunctionType(fn.__code__,g,fn.__name__,fn.__defaults__,fn.__closure__);return fn(self.month,kind,X,horizon)
    def selection(self,X):
        out={}
        if 'short' in self.banks:out['short']=env['select'](self.infer('short',X,120000))
        if 'wide' in self.banks:
            a=env['select'](self.infer('wide',X,120000));b=env['select'](self.infer('wide',X,300000));out['wide']=np.where(a==b,a,0)
        return out

def shadow_eligible(base,alt,buffer):
    """Original shadow.py flat-prefix eligibility. Both sides require an
    observed account prefix at the same clock. No execution authority here."""
    if base['key_ord']!=alt['key_ord']:raise ValueError('different account clocks')
    return bool(not base['open'] and base['reserve']<buffer and alt['open']==0 and alt['closed']>0 and alt['net']>max(0.,base['net'])+1e-8 and alt['min_equity']>=base['min_equity']-1e-8 and alt['late']<=base['late'] and alt['reserve']>=base['reserve']-1e-8)
def shadow_request(base,alternatives,buffer):
    eligible=[a for a in alternatives if shadow_eligible(base,a,buffer)]
    if not eligible:return None
    a=max(eligible,key=lambda z:z['net']);return dict(mode=a['mode'],earliest_ordinal=int(base['key_ord'])+1,account_balance_transfer=False,reference_only=True)

class EpisodeReceiver:
    """Account-level pre-offer context: available to each of the six specialists,
    never presented as a separate book's financial outcome. A whole-account
    teacher is supplied separately from a full independent episode replay."""
    def __init__(self,q,f,month):
        self.q=q;self.f=np.asarray(f)[::2];self.month=month;self.bank=EpisodeBank(month);self.contexts=[];self.books={}
        assert np.all(np.diff(self.f)>0) and self.f.min()>0 and self.f.max()<len(q)
    def connect(self,cutoff):
        t=self.q['t'][self.f];starts=np.r_[0,np.flatnonzero((t//1800000)[1:]!=(t//1800000)[:-1])+1];starts=starts[self.f[starts]-1<cutoff]
        obj=SimpleNamespace(f=self.f,q=self.q,times=np.ascontiguousarray(self.q['t']));X=np.stack([original_features(obj,int(k)) for k in starts]) if len(starts) else np.empty((0,35),'f4');assert X.shape==(len(starts),35) and np.isfinite(X).all()
        reference=self.bank.selection(X) if len(X) else {};self.contexts=[dict(start=int(k),observed=int(self.f[k]-1),features=X[i],selection={k:int(a[i]) for k,a in reference.items()},origin='native-preoffer-source-context') for i,k in enumerate(starts)];self.books={(b,s):tuple(self.contexts) for b in range(3) for s in (0,1)}
        return dict(contexts=len(self.contexts),source_context_recipients=len(self.books),available_banks=list(self.bank.banks),reference_selections={k:int((v!=0).sum()) for k,v in reference.items()},full_independent_book_episode_teachers=0,fit_called=False,authority_changed=False)
