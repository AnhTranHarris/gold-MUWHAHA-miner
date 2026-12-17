"""HFT01 original preceding-month source fit/calibration, no model fit.
Reference schedules and independent comparator paths are NOT native book cash.
"""
from pathlib import Path
from functools import lru_cache
import json,hashlib,zipfile
import numpy as np
import pandas as pd
from hft01_07_learner_connection import H1, namespace, DeferredCall, W, D
FZ=D/'HybridGate_ENTRY_FREEZE_V21_20261128'
REF=W.parent/'TL_V16_MASK_REPAIR_WORK/archives'
PARENT=(W/'original_h06r_cycle4c',W/'original_h06r_cycle4p/H06R4S',W/'original_h06r_cycle4u_4x/H06R4X')
HFT=D/'HFT01/run.py'
RPATH=D/'DDEI06/research.py'
def pins(p):return {n:h for h,n in (l.split(maxsplit=1) for l in p.read_text().splitlines())}
RAW_PINS={Path(n).name:h for n,h in pins(FZ/'audit/RAW_QUOTES.sha256').items()}
FZ_PINS=pins(FZ/'SHA256SUMS')
REF_PINS={Path(n).name:h for n,h in pins(D/'HFT02/DEPENDENCIES.sha256').items()}
def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pinned(p,expected):
    if digest(p)!=expected:raise ValueError(f'HFT01 original source mismatch: {p}')
    return p
F=namespace(FZ/'load_entries.py',('load_entries',),(),ROOT=FZ,CONFIGS=json.loads((FZ/'configurations.json').read_text()))
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
R=namespace(RPATH,('source','grade'),(),B=REF,zipfile=zipfile,pd=pd);R.LAT=[0,250,1000]
ORIGINAL=namespace(HFT,('indices','make','extract','subset','basis','ridge','trainrows','fit','_predict','predict','replay','score','calibrate'),('FAMILIES','MODES','DUR','HI','LEVEL'),DLL=H1[False].extract.__globals__['DLL'],DIMS=96,A=11,L=3,H=7,M=8,R=R,LAT=R.LAT)

def original_schedule(m,q):
    # Same original HFT01 -> DDEI06 parent schedule and sparse requests.
    fn=f'month{m:02}.npz';pinned(FZ/'entries'/fn,FZ_PINS['entries/'+fn]);c='R99 broad'
    d=F.load_entries(m,c);f=d['fill_ordinal'];s=d['side']
    for x,k in [('t','fill_ms'),('b','fill_bid_cents'),('a','fill_ask_cents')]:np.testing.assert_array_equal(q[x][f],d[k])
    for i,folder in enumerate(PARENT):
        name=f'{"decisions" if i==0 else "changes"}_{m}.npz';receipt=json.loads((folder/f'complete_{m}.json').read_text());pinned(folder/name,receipt.get('files',receipt)[name])
        with np.load(folder/name,allow_pickle=False) as z:
            if i==0:r=z[c].astype('i4')
            else:
                k=c+('_ledger_race_profit' if i==1 else '_ledger_profit')
                if k+'_index' in z:r[z[k+'_index']]=z[k+'_request']
    if not len(f)==len(s)==len(r):raise ValueError('HFT01 parent population')
    return f,s,r

class OriginalHFT01Fold:
    """Read-only earlier-month source contract; separate from native book prior."""
    def __init__(self,raw,decision_month,decision_ms):
        self.raw=Path(raw);self.month=int(decision_month);self.cutoff=int(decision_ms);self.lanes={}
        if not 1<=self.month<=10:raise ValueError('original HFT01 month')
    @lru_cache(maxsize=1)
    def population(self):
        m=self.month-1
        if m<1:raise ValueError('original January is cold start')
        tape=pinned(self.raw/f'month{m:02}.bin',RAW_PINS[f'month{m:02}.bin']);q=np.memmap(tape,Q,'r')
        if int(q['t'][-1])>=self.cutoff:raise ValueError('HFT01 source month not earlier than decision frontier')
        p=next(REF.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'));pinned(p,REF_PINS[p.name])
        gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4')
        f,s,r=original_schedule(m,q);ix=ORIGINAL.indices(m,0,len(f))[0];z=ORIGINAL.make(q,f,s,r,ix)
        f,s,r,verified=R.source(m,q,gap);si=ORIGINAL.indices(m,4,len(f))[0];src=ORIGINAL.make(q,f,s,r,si)
        days=np.unique(q['t'][z['f']]//86400000);cut=int(days[int(len(days)*.7)]*86400000)
        valid=ORIGINAL.subset(z,np.flatnonzero(q['t'][z['f']]>=cut))
        return q,gap,z,src,valid,cut,verified
    def fit_arguments(self,key):
        if key not in self.lanes:raise KeyError('HFT01 recipient lane not registered')
        q,gap,z,src,valid,cut,_=self.population()
        return DeferredCall.bind(ORIGINAL.fit,q,z,src,cut,prior_role='original-signed-reference-not-independent-book')
    def calibration_arguments(self,key,models):
        if key not in self.lanes:raise KeyError('HFT01 recipient lane not registered')
        if models is None:raise ValueError('genuine earlier-fitted HFT01 model required; original missing bank not substituted')
        q,gap,z,src,valid,cut,_=self.population()
        return DeferredCall.bind(ORIGINAL.calibrate,q,gap,valid,models,prior_role='original-signed-reference-not-independent-book')
    def attach(self,receiver):
        self.lanes=dict(receiver.lanes);receiver.original_reference_fold=self
        return dict(source_month=self.month-1 if self.month>1 else None,recipient_lanes=len({k[0] for k in self.lanes}),recipient_origins=len(self.lanes),original_fit_and_calibration_callable=True,standalone_frozen_bank_recovered=False,fit_called=False,authority_changed=False)
    def receipt(self):
        q,gap,z,src,valid,cut,n=self.population()
        return dict(source_month=self.month-1,quotes=len(q),historical_reference_rows=n,selected_main_paths=len(z['f']),selected_comparator_paths=len(src['f']),main_events=len(z['o']),comparator_events=len(src['o']),fit_main_events=len(ORIGINAL.trainrows(z,q,cut)),fit_comparator_events=len(ORIGINAL.trainrows(src,q,cut,True)),calibration_paths=len(valid['f']),calibration_events=len(valid['o']),cutoff_ms=cut,policy_variants=list(ORIGINAL.MODES),fit_called=False,authority_changed=False)
