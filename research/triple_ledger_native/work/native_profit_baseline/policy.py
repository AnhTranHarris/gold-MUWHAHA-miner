"""Explicit baseline authority; no deletion of any ledger, source or model."""
import numpy as np
class ProfitBaseline:
 def __init__(self,mode,profit_weight):
  if mode not in ('inherited','profit-baseline') or not np.isfinite(profit_weight) or profit_weight<.20:raise ValueError('invalid research control')
  self.mode=mode;self.profit_weight=profit_weight;self.count=0;self.eligible=0;self.switches=0;self.loss_eligible=0
 def choose(self,bank,k,dual,proposal,observer):
  self.count+=1
  # Every source and reciprocal learner has already run, including Loss.
  # The existing native research publication is also retained by observer.
  if self.mode=='inherited':return proposal
  row=bank.frames[k]
  self.loss_eligible+=int(bank.loss_valid[k])
  # Preserve native Dual admission. No substitute scores at cold start.
  if dual<0:return dual
  state=int(bank.states[k]);state=6 if state<0 else state
  if state>6:raise ValueError('invalid reservation state')
  v=row['value'];mask=row['valid']
  if not (mask[0,:,31+state].all() and mask[1,:,2].all()):return dual
  self.eligible+=1
  # Original direct and Actual terms are already in the R99 quality; replace
  # only its original .20 Max Profit term by explicitly requested research weight.
  score=v[0,:,31+state].astype('f8')+(self.profit_weight-.20)*(v[1,:,2].astype('f8')-.5)
  if not np.isfinite(score).all():raise ValueError('nonfinite inherited forecast')
  side=int(score[1]>score[0]) if score[0]!=score[1] else int(dual)
  self.switches+=int(side!=dual)
  return side
 def receipt(self):
  return dict(mode=self.mode,profit_weight=self.profit_weight,original_profit_weight=.20,offers=self.count,eligible_admitted=self.eligible,switched=self.switches,loss_forecast_eligible=self.loss_eligible,loss_decision_authority=0 if self.mode=='profit-baseline' else 'original',original_admission_fixed=True,new_fit=False)
