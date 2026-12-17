"""Connection-only chronological R05 A–E and R08 G/geometry/H/financial receivers.

Reuse the original native history readers and original argument builders. The
R05 rolling prior-month fold is distinct from the R08 source experiments
(February G, early-July H/H3 and isolated July account windows). Retrieving
mature native observations does not create source reset-window membership,
independent whole-account labels, a forecast, or a training authorization.
"""
from functools import lru_cache, partial
from pathlib import Path
import numpy as np
from native_prior_handoffs import CommittedHistory

SIDES=tuple((b,s) for b in range(3) for s in range(2))
LANES=tuple((r,rs,t,ts) for r,rs in SIDES for t,ts in [(r,rs),*[(b,s) for b,s in SIDES if b!=r]])
R08_VARIANTS=tuple((v,None) for v in range(6))+tuple((v,role) for v in (9,10,11,12,13,14,15,16) for role in (0,1))+tuple((v,None) for v in ('H3R','H3X','chain'))

def lane_identity(key):
    if key not in LANES:raise ValueError('foreign protection recipient lane')
    return key[:2],key[2:]

class R05PriorHistory:
    def __init__(self,output,raw_root,month,cutoff):
        self.output=Path(output);self.month=int(month);self.cutoff=int(cutoff)
        # Original R05 first fit is February -> March, not January -> February.
        self.ref=CommittedHistory.find(output,raw_root,month-1,'r05_native_history','r05_native',cutoff) if 3<=month<=9 else None

    @staticmethod
    def reopen(ref,cutoff,*,diagnostic=False):
        from r05_native_connection import R05History
        h=R05History.load(ref.path,ref.tape,ref.sha256)
        if int(h.data['month'])!=ref.month or int(h.q['t'][-1])>=cutoff or (not diagnostic and not bool(h.data['complete_month'])):raise ValueError('R05 prior chronology')
        return h

    @lru_cache(maxsize=1)
    def history(self):
        if self.ref is None:raise FileNotFoundError('complete original preceding R05 history unavailable')
        return self.reopen(self.ref,self.cutoff)

    @staticmethod
    def plan_history(history,key,month,output,*,diagnostic=False):
        r,t=lane_identity(key)
        # Existing original reader preserves directional loops, embargo and
        # original A–E arguments. This is deferred preparation, not fitting.
        return history.plans(r,t,month,Path(output)/'deferred_r05'/f'm{month:02}',diagnostic=diagnostic)

    def plan(self,key):
        return self.plan_history(self.history(),key,self.month,self.output)

    def workflow(self,key,target):
        r,t=lane_identity(key)
        if int(target.data['month'])!=self.month or not bool(target.data['complete_month']):raise ValueError('R05 complete target month required for original evaluation workflow')
        return self.history().workflows(r,t,target,self.output/'deferred_r05'/f'm{self.month:02}')

    def attach(self,receiver):
        if int(receiver.data['month'])!=self.month:raise ValueError('R05 current month identity')
        receiver.prior_history=self
        receiver.prior_recipient_lanes={key:{'fit_arguments':partial(self.plan,key),'evaluation_workflows':partial(self.workflow,key,receiver)} for key in LANES}
        return dict(source_month=self.month-1 if 3<=self.month<=9 else None,available=self.ref is not None,original_first_model_month=3,recipient_lanes=len(receiver.prior_recipient_lanes),deferred_variant_interfaces=len(LANES)*5,fit_called=False,authority_changed=False)

class R08PriorHistory:
    def __init__(self,output,raw_root,month,cutoff):
        self.month=int(month);self.cutoff=int(cutoff);self.refs={}
        for m in range(1,self.month):
            ref=CommittedHistory.find(output,raw_root,m,'r08_native_history','r08_native',cutoff)
            if ref is not None:self.refs[m]=ref

    @staticmethod
    def reopen(ref,cutoff,*,diagnostic=False):
        from r08_native_connection import R08History,QT
        h=R08History.load(ref.path,ref.tape,ref.sha256)
        q=np.memmap(ref.tape,QT,'r')[:int(h.data['quote_rows'])]
        if int(h.data['month'])!=ref.month or int(q['t'][-1])>=cutoff or (not diagnostic and not bool(h.data['complete_month'])):raise ValueError('R08 prior chronology')
        # Every native book record is already matured inside its source tape.
        b=h.data['book'];frontier=int(h.data['frontier'])
        if len(b) and (np.any(b[:,5]<0) or np.any(b[:,5]>=frontier) or np.any(q['t'][b[:,5]]>=cutoff)):raise ValueError('R08 unmatured prior book evidence')
        return h

    @lru_cache(maxsize=1)
    def history(self,m):
        if m not in self.refs:raise FileNotFoundError(f'complete earlier R08 history {m:02} unavailable')
        return self.reopen(self.refs[m],self.cutoff)

    @staticmethod
    def plan_history(history,month,key,variant,role=None,*,diagnostic=False):
        r,t=lane_identity(key)
        if (variant,role) not in R08_VARIANTS:raise ValueError('foreign R08 variant/role')
        m=int(history.data['month'])
        if m>=month or (not diagnostic and not bool(history.data['complete_month'])):raise ValueError('R08 earlier complete month only')
        p=history.plans(r,t,variant,source_role=role,diagnostic=diagnostic)
        # No generic rolling-fit substitution for the original source windows.
        # Plans expose native evidence and original callables, but no model
        # training or inferred original reset-account membership.
        return dict(p,observation_month=m,decision_month=month,training_eligible=False,fit_called=False,authority_changed=False)

    def plan(self,m,key,variant,role=None):
        return self.plan_history(self.history(m),self.month,key,variant,role)

    def attach(self,receiver):
        if int(receiver.data['month'])!=self.month:raise ValueError('R08 current month identity')
        receiver.prior_history=self
        receiver.prior_recipient_lanes={key:{} for key in LANES}
        # One separate original plan for each historical month, role and lane.
        # No concatenation, model pooling or role relabeling.
        for key in LANES:
            receiver.prior_recipient_lanes[key]={m:{(v,role):partial(self.plan,m,key,v,role) for v,role in R08_VARIANTS} for m in self.refs}
        return dict(available_months=sorted(self.refs),missing_months=[m for m in range(1,self.month) if m not in self.refs],recipient_lanes=len(LANES),variant_role_interfaces_per_month=len(LANES)*len(R08_VARIANTS),deferred_prior_interfaces=len(self.refs)*len(LANES)*len(R08_VARIANTS),original_G_reference_fit_month=2,original_H_H3_reference_fit_end='2026-07-20',isolated_financial_reference_not_native_cash=True,independent_full_policy_labels_created=0,fit_called=False,authority_changed=False)
