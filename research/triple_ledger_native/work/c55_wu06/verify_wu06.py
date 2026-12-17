import json,numpy as np,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
prior=np.load(D.parent/'c55_wu05/native_temporal_predictions.npz');now=np.load(D/'native_temporal_predictions.npz')
for k in ['clock','base','month','ids','obs','classes','cash','A','P','scores','adaptive','choose','quality']:
 assert np.array_equal(prior[k],now[k][:len(prior[k])]),k
prot=np.load(D/'protection_predictions.npz');direct=np.load(D/'direct_predictions.npz');factor=np.load(D/'factor_predictions.npz')
assert np.array_equal(prot['ids'],now['ids']) and prot['actual_ok'].all()
assert (prot['observation']>now['clock'][now['ids']]).all() and (now['obs']>now['clock'][now['ids']]).all()
for v in (prot,direct,factor):
 assert np.array_equal(v['base'],now['base']) and np.array_equal(v['ids'],now['ids']) and np.array_equal(v['clock'],now['clock'])
 assert np.all(v['pick'][~np.isin(now['base'],[0,1])]==now['base'][~np.isin(now['base'],[0,1]),None])
assert np.all(prot['pick'][~prot['conf'],:9]==now['base'][~prot['conf'],None])
assert np.all(direct['pick'][~prot['conf'],:7]==now['base'][~prot['conf'],None])
assert np.all(factor['pick'][~prot['conf'],:6]==now['base'][~prot['conf'],None])
# New later-period forecasts append without changing earlier model forecasts.
mayp=np.load(D/'protection_predictions_may_extended.npz');mayd=np.load(D/'direct_predictions_may_extended.npz');mayf=np.load(D/'factor_predictions_may_extended.npz')
for prev,new,keys in [(mayp,prot,['pick','p','cond_both','risk','dir_risk']),(mayd,direct,['pick','pred']),(mayf,factor,['pick','pred','risk'])]:
 for k in keys:
  u=prev[k];v=new[k][:len(u)]
  np.testing.assert_allclose(u,v,atol=1e-6,rtol=1e-6)
r=json.load(open(D/'protection_result.json'));dr=json.load(open(D/'direct_result.json'));fr=json.load(open(D/'factor_result.json'));nat=json.load(open(D/'native_temporal_result.json'))
out={'scope':'simulated native entry and paired executable quote-path shadow grading only','parent_WU05_forecast_identity':True,'May_continuation_forecast_reproduction':True,'original_authority_changed':False,'all_matched_have_actual_settlement_15_30_seconds':True,'teacher_strict_observation':True,'quotes':nat['quotes'],'offers':nat['native_offers'],'paired':nat['paired'],'matured_records':nat['matured_records'],'solves':nat['solves'],'converged':nat['converged'],'ref_risk_training':json.load(open(D/'reference_risk_receipt.json')),'may_tape_sha256':'5953be9df2f25b7f529f79ddc6599008be8e6125387b5e108df3fef8bc0f0b92','june_tape_sha256':'40e20e6e4b16f69ae897c33c428aa085a8a925ae86d16fd675623fbbd2228bdd','May_progress':json.load(open(D/'m05_fast/progress.json')),'June_progress':json.load(open(D/'m06_fast/progress.json')),'results':{}}
for scope in ['all_actual_all','prior_WU05_actual_all','new_May_extension_actual_all','new_June_actual_all','new_all_actual_all']:
 a=r['results'][scope];b=dr['grade'][scope];c=fr['grade'][scope]
 assert a['n']==b['n']==c['n']
 out['results'][scope]={'cohort':{k:v for k,v in a.items() if k!='methods'},'joint':a['methods'],'direct':b['methods'],'factor':c['methods']}
 print(scope,out['results'][scope]['cohort'])
 for k,v in [('joint',a['methods']),('direct',b['methods']),('factor',c['methods'])]:
  print(k,[(n,x['strict_zone_rescue'],x['direction_rescue'],x['direction_damage'],x['strict_zone_damage'],x['correct'],x['target_hits'],x['safety_utility']) for n,x in v.items()])
(D/'receipt.json').write_text(json.dumps(out,indent=2))
