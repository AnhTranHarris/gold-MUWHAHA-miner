"""Source-specific earlier-month original 4U fitting and calibration boundaries.
The connection is callable without running fit. Source and native banks are distinct.
"""
from types import MappingProxyType
from inspect import signature
import numpy as np
import pandas as pd
from h06r4u_pretraining import ContractSource,D
from h06r4u_event_connection import FitBinding,FitIdentity,FitState,ORIGINAL,MODES,U,H,LAT,ro,CF

class ChronologicalFold:
    def __init__(self,prior,next_month,receiver=None):
        if next_month!=prior.month+1 or not 2<=next_month<=9:raise ValueError('4U original earlier-month only')
        self.prior=prior;self.month=next_month;self.receiver=receiver
        self.source_z=prior.sample(CF[0]);days=np.unique(self.source_z['t']//86400000)
        self.split=int(days[int(.65*len(days))]*86400000)
        self.complete=receiver is None or receiver.cutoff==len(prior.q)-1
    def source(self,side,mode):
        z={k:v[self.source_z['s']==side] for k,v in self.source_z.items()}
        mask=z['t']+32000<self.split
        identity=FitIdentity('source',(-1,side),'reference',(-1,side),mode,self.month,len(self.prior.q)-1)
        return FitBinding(identity,z,mask,prior_month=self.prior.month,complete_frontier=True),ro(z['t']>=self.split)
    def native(self,key,mode,peer=False):
        rec=self.receiver
        if rec is None:raise ValueError('native evidence unavailable')
        teacher=key[2:] if peer else key[:2]
        if teacher[0]<0:return None
        rows=[(p,ready) for _,a,b,ready in rec.read(key,rec.cutoff) for p in [b if peer else a] if p is not None]
        if not rows:return None
        rows.sort(key=lambda a:(a[0]['fill'],a[1]));ps=[p for p,_ in rows]
        assert all((p['book'],p['side'])==teacher and p['observation_provenance']=='native_contract_event' for p in ps)
        z={k:np.concatenate([p['source_inputs'][k] for p in ps]) for k in ps[0]['source_inputs']}
        ready=np.asarray([r for _,r in rows],'i4');assert np.all(ready<rec.cutoff)
        mask=(z['t']+32000<self.split)&(self.prior.q['t'][ready]<self.split)
        cal=z['t']>=self.split;assert not (mask&cal).any()
        identity=FitIdentity('native',key,'peer' if peer else 'own',teacher,mode,self.month,rec.cutoff)
        return FitBinding(identity,z,mask,prior_month=self.prior.month,complete_frontier=self.complete),ro(cal)
    def frozen_calibration(self,binding,cal,source):
        """Exact source scoring path; no new threshold or fit. Native fold plans
        are not given the historical source coefficients as native learned state."""
        if binding.identity.domain!='source' or source.month!=self.month:raise ValueError('original source fold only')
        z=binding.z;mode=binding.identity.mode;pred=U['predict'](z,mode,{},source.bank[mode]);q=self.prior.q;gap=self.prior.gap
        for role,name in ((0,'loss'),(1,'profit')):
            for th in (0,10,25,50,100):
                j=U['select'](z,pred,{name:th},role);rr=U['requests'](z,j)
                yield tuple(U['score'](q,gap,z,rr,cal,l) for l in LAT)

def verify_fold_plan(rec,next_month):
    fold=ChronologicalFold(rec.source,next_month,rec);native=source=blocked=0
    next_source=ContractSource(rec.source.raw.with_name(f'month{next_month:02}.bin'),next_month);calrows={};heads=0
    for side in (0,1):
        for mode in MODES:
            binding,cal=fold.source(side,mode);assert not (binding.mask&cal).any();source+=1
            expected={(j['group'],j['action']) for j in binding.jobs if j['enabled']}
            assert expected=={k for k in next_source.bank[mode] if k[0]//2==side};heads+=len(expected)
            for i,sc in enumerate(fold.frozen_calibration(binding,cal,next_source)):
                for l,a in enumerate(sc):
                    row=calrows.setdefault((mode,i,l),{k:0 for k in a})
                    for k,v in a.items():row[k]+=v
            try:binding.fit();raise AssertionError('training unlocked')
            except PermissionError:blocked+=1
    for key in rec.histories:
        for peer in (False,True):
            for mode in MODES:
                plan=fold.native(key,mode,peer)
                if plan is None:continue
                binding,cal=plan;assert not (binding.mask&cal).any();native+=1
                try:binding.fit();raise AssertionError('training unlocked')
                except PermissionError:blocked+=1
    archived=pd.read_csv(D/f'cal_{next_month}.csv');checks=0
    for mode in MODES:
        for i in range(10):
            role='loss' if i<5 else 'profit';th=(0,10,25,50,100)[i%5]
            rows=[calrows[mode,i,l] for l in range(3)]
            ref=archived[(archived['mode']==mode)&(archived['role']==role)&(archived['threshold']==th)].iloc[0]
            assert min(r['delta_cents'] for r in rows)==ref['worst_delta'] and max(r['lost_known'] for r in rows)==ref['lost_known'] and rows[0]['changed']==ref['changed'];checks+=1
    return dict(source_fold_bindings=source,native_fold_bindings=native,blocked_fold_fits=blocked,source_frozen_heads=heads,source_calibration_rows=checks,split_ms=fold.split,complete_native_frontier=fold.complete)
