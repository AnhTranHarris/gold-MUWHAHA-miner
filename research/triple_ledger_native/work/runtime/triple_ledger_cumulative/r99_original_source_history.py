"""Lazy original R99 chronological source teacher and calibration inputs.
Keeps historical frozen domain separate from corrected native nine-source basis.
The original historical normal-equation recovery remains preserved. No model fit,
threshold selection, or residual invocation occurs in this source provider.
"""
from functools import lru_cache
from pathlib import Path
import tempfile,subprocess
import numpy as np,pandas as pd
from v9_source import load
from r99_book_connection import SourceMath,ROOT,immutable
from r99_gram_connection import digest
from v16_source import RATE,CONFIG
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
class OriginalHistory:
    def __init__(self,raw,math=None):
        self.raw=Path(raw);self.math=math or SourceMath();self.source=ROOT/'original_v16';self.pins={Path(f).name:h for h,f in (l.split() for l in (self.source/'RAW_QUOTES.sha256').read_text().splitlines())}
        self.first=load(self.source/'policy_research.py',{'first_policy'},dict(pd=pd,O=self.source,lib=self.math.lib,basis=self.math.r['basis'],statefeat=self.math.r['statefeat'],RATE=RATE))['first_policy']
    @lru_cache(maxsize=1)
    def month(self,m):
        p=self.raw/f'month{m:02}.bin';assert digest(p)==self.pins[p.name];q=np.memmap(p,QT,'r')
        with np.load(ROOT/'v16_archive_union_all_months.npz') as u:
            f=np.ascontiguousarray(u[f'f{m}'],'i4');mask=np.ascontiguousarray(u[f'mask{m}'],'i4');p0=np.ascontiguousarray(u[f'p{m}'],'i1')
        # Use the exact same original-source cache as the protected schedule.
        # A nonstandard pinned tape directory still uses the original scanner.
        if self.raw.resolve()==(ROOT.parent/'tl_range05_scratch/raw').resolve():
            from v12_full_month_inputs_archive_parity import prepare_original_sources
            prepare_original_sources((m,));cache=ROOT.parent/'tl_gram_scratch'
            if not np.array_equal(f,np.fromfile(cache/f'f{m}.bin','i4')):raise ValueError('original source offer identity mismatch')
            x=np.memmap(cache/f'x{m}.bin','f4','r').reshape(-1,140);y=np.memmap(cache/f'y{m}.bin','i4','r').reshape(-1,5)
        else:
            with tempfile.TemporaryDirectory(prefix='r99_original_source_') as d:
                d=Path(d);f.tofile(d/'f');subprocess.run(['g++','-O3','-std=c++17',str(self.source/'scan.cpp'),'-o',str(d/'scan')],check=True)
                subprocess.run([str(d/'scan'),str(p),str(d/'f'),str(d/'x'),str(d/'y'),'0'],check=True)
                x=np.fromfile(d/'x','f4').reshape(-1,140);y=np.fromfile(d/'y','i4').reshape(-1,5)
        a={k:immutable(v) for k,v in dict(f=f,mask=mask,p=p0,dt=q['t'][f-1],t=q['t'][f],x=x,y=y).items()};return a,int(q['t'][0]),int(q['t'][-1])
    @lru_cache(maxsize=6)
    def records(self,m,mode):
        a,first,last=self.month(m);p=a['p'][:,mode].copy();co,st,chosen,score,th=self.first(a,p,mode,m);return m,last,self.math.original_record(a,p,co,st,chosen,m,mode)
    def fold(self,m,mode):
        if m==1:return {} # original no-model warmup
        first=int(np.memmap(self.raw/f'month{m:02}.bin',QT,'r',shape=(1,))['t'][0]);history=[self.records(k,mode) for k in range(max(1,m-3),m)];return self.math.original_fold(mode,m,history,first)
    def calibration(self,m,mode):
        if m<=2:return {} # original previous month's model did not exist
        k=m-1;a,first,last=self.month(k);p=a['p'][:,mode];scores=np.empty((2,len(p),7,2),'f4')
        # Read existing original forward-fold model. This is never a native bank.
        for s in range(2):
            B=self.math.r['basis'](a,s);D=self.math.history.prior(mode,k,'direct',s,first).weights;A=self.math.history.prior(mode,k,'actual',s,first).weights;V=self.math.history.prior(mode,k,'virtual',s,first).weights;ac=B@A;vi=B@V
            for st in range(7):
                for lo in range(0,len(p),20000):
                    j=slice(lo,min(len(p),lo+20000));g=self.math.r['statefeat'](B[j],st)@D;scores[0,j,st,s]=self.math.reference_score(mode,g,ac[j],vi[j]);scores[1,j,st,s]=g[:,0]+.25*(g[:,1]-RATE[mode]*g[:,2])-.15*g[:,3]
        with np.load(self.source/f'decisions_{mode}_{k}.npz') as z:cf=np.where(np.unpackbits(z['R93_94_both_chosen'])[:len(p)],np.unpackbits(z['R93_94_both_sell'])[:len(p)],-1).astype('i1')
        # Original source population explicitly includes unknown labels. The
        # source monthly close is the archived finalization clock, not a
        # manufactured per-trade settlement timestamp.
        cutoff=int(np.memmap(self.raw/f'month{m:02}.bin',QT,'r',shape=(1,))['t'][0]);ready=np.full(len(p),last,'i8');previous=(a,p,scores,cf,ready)
        conf=[('R98_policy_value',0,'quality',0),('R99_unified',1,'quality',0),('R100_cooperative',0,'quality',1),('R100_volume',0,'volume',1),('R100_cash',1,'cash',0)]
        return {cfg[0]:self.math.original_calibration(previous,cfg,cutoff) for cfg in conf}

class OriginalReferenceHandoff:
    """Deferred original R99 source folds and authenticated historical priors.

    Historical comparison only: never substitute historical coefficients for
    independent native own/peer heads, or invent an original Loss prior.
    """
    def __init__(self, history, month):
        self.history=history; self.month=int(month)
        if not 1<=self.month<=9: raise ValueError('invalid R99 source month')
        path=history.raw/f'month{self.month:02}.bin'
        if digest(path)!=history.pins[path.name]: raise ValueError('foreign original source tape')
        self.cutoff=int(np.memmap(path,QT,'r',shape=(1,))['t'][0])
    def fit_arguments(self, mode):
        if mode not in (0,1): raise ValueError('original schedule')
        if self.month==1: return {}
        result=self.history.fold(self.month,mode)
        ref=self.history.math.history.receipts[mode][self.month]
        if set(result)!={(s,r) for s in (0,1) for r in ('direct','actual','virtual')}:
            raise ValueError('incomplete original R99 learner fold')
        for (s,r),args in result.items():
            p=self.prior(mode,r,s)
            X,Y,reg=args.args
            if X.shape!=(ref['sample_counts'][r+str(s)],len(p.weights)) or Y.shape!=(len(X),p.weights.shape[1]) or reg!=(180 if r=='direct' else 220):
                raise ValueError('original R99 fold shape/chronology differs from recovered source receipt')
        return result
    def prior(self,mode,role,side):
        if self.month==1: raise ValueError('original January cold start has no prior')
        return self.history.math.history.prior(mode,self.month,role,side,self.cutoff)
    def calibration_arguments(self,mode):
        if mode not in (0,1): raise ValueError('original schedule')
        return self.history.calibration(self.month,mode)
    def attach(self, chronology):
        from r99_book_connection import ORIGINS,LANES
        if chronology.c.month!=self.month or int(chronology.c.q['t'][0])!=self.cutoff:
            raise ValueError('reference and native month identity mismatch')
        chronology.original_reference=self
        chronology.c.original_reference=self
        return dict(source_domain='original archived R99 two-ledger reference, not independent native heads',month=self.month,
                    original_fit_months=list(range(max(1,self.month-3),self.month)),
                    original_fit_interfaces=12 if self.month>=2 else 0,
                    original_prior_interfaces=12 if self.month>=2 else 0,
                    original_calibration_interfaces=10 if self.month>=3 else 0,
                    native_recipient_lanes=len(LANES),native_recipient_origins=len(ORIGINS),
                    native_loss_prior_available=False,shared_reference_only=True,
                    fit_called=False,residual_called=False,calibration_called=False,authority_changed=False)
