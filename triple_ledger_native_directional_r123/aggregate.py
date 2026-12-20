import json,pathlib
P=pathlib.Path(__file__).parent
keys=('n','correct','ties','high_n','high_correct','exclusive','exclusive_correct','zone','oracle_zone','virtual_peak_sum','oracle_peak_sum','robust_peak_sum','robust_oracle_sum')
counts=('quotes','offers','prior_offers','original_clock_offers','censored','virtual_maturities','loss_switches','loss_zone_rescues','loss_zone_damage','loss_direction_rescues','loss_direction_damage')
def agg(months,folder='full'):
 a=[json.load(open(P/'results'/folder/f'm{m:02}.json')) for m in months];z={k:sum(x[k] for x in a) for k in counts};z['additional_offers']=z['offers']-z['prior_offers'];z['opportunity_increase_pct']=100*z['additional_offers']/z['prior_offers'];z['runtime_s_per_month']=[x['runtime_s'] for x in a];z['qps_per_month']=[x['qps'] for x in a];z['grades']={}
 for head in a[0]['grades']:
  g={k:sum(x['grades'][head][k] for x in a) for k in keys};n=g['n']-g['ties'];g['unique_direction_pct']=100*(g['correct']-g['ties'])/n if n else None;g['exclusive_profit_zone_direction_pct']=100*g['exclusive_correct']/g['exclusive'] if g['exclusive'] else None;g['high_direction_pct_including_ties']=100*g['high_correct']/g['high_n'] if g['high_n'] else None;z['grades'][head]=g
 return z
if __name__=='__main__':
 x={'full':agg(range(1,10)),'chronological_feb_sep':agg(range(2,10)),'legacy_eligible_jun_sep':agg(range(6,10)),'aug_sep_frozen':agg([8,9]),'monthly':{m:agg([m]) for m in range(1,10)},'nine_month_parallel_wall_seconds':95,'cold_prefix':json.load(open(P/'results/cold_prefix_receipt.json')),'fit_months':[1,2,6,7],'fit_quotes':32224797,'fit_valid_pairs':2761110}
 try:x['aug_sep_calibrated']=agg([8,9],'calibrated')
 except FileNotFoundError:pass
 (P/'summary.json').write_text(json.dumps(x,indent=2));print('full',x['full']['offers'],x['full']['additional_offers'],x['full']['opportunity_increase_pct']);print('cold qps',[v['qps'] for v in x['cold_prefix']])
 for key in ['aug_sep_frozen','aug_sep_calibrated']:
  if key not in x:continue
  s=x[key];print(key,[(k,round(g['unique_direction_pct'],3),round(g['exclusive_profit_zone_direction_pct'],3)) for k,g in s['grades'].items()]);print('loss zone',s['loss_zone_rescues'],s['loss_zone_damage'],'direction',s['loss_direction_rescues'],s['loss_direction_damage'])
