import json
from plerci_branch_release_connection import *
cut=int(np.datetime64('2026-05-01','ms').astype('i8'));source=source_branch_teachers(4);b={k:branch_fit_arguments(v,k,cut,origin='original-account-branch-research') for k,v in source.items()};assert all(len(v)==2 for v in b.values())
# Original later-month model and prior-day adaptive local model operate on the
# exact original May source population. Source reference only, no new fit.
v=source_branch_teachers(5);model=B['Model']();a=v['first120000'];p=[]
for arm in (1,2):
 t=a[a.arm==arm];pr=model.predictions('first120000',arm,t[B['F1']].to_numpy('f4'));assert np.isfinite(pr).all();p.append(len(pr))
local=B['Adaptive']();sample=a.iloc[0];day=int(sample.first_ms//86400000*86400000);x=sample[B['F1']].to_numpy('f8');requests={k:int(local.choose(x,day,k)) for k in ('adaptive','adaptive_joint')}
# Preserve exact release teacher domains including the original capital heads.
rel=pd.concat([R['data'](m) for m in (3,4)],ignore_index=True);cap=pd.concat([R['dataset'](m) for m in (3,4)],ignore_index=True);rb=release_fit_arguments(rel,cut,False,origin='original-release-research');cb=release_fit_arguments(cap,cut,True,origin='original-capital-branch-research')
r=dict(branch_source_rows={k:len(v) for k,v in source.items()},branch_deferred_contracts={k:sum(map(len,v.values())) for k,v in b.items()},branch_forward_reference_rows=sum(p),prior_day_adaptive_reference_requests=requests,release_source_rows=len(rel),capital_source_rows=len(cap),release_deferred_contracts=sum(map(len,rb.values())),capital_deferred_contracts=sum(map(len,cb.values())),fit_called=False,authority_changed=False,source_scope='original complete independent account research outcomes, not native book-specific simulations')
(W/'plerci_branch_release_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
