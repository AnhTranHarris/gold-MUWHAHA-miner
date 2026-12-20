"""Same-identity grading, no archived side used at inference."""
import pathlib,json,numpy as np,hashlib
P=pathlib.Path(__file__).resolve().parent
def group(months):
 xs=[json.load(open(P/f'results/replay/m{m:02}.json')) for m in months];keys=['quotes','offers','prior_offers','censored','actual_admitted','actual_settled','actual_cancelled','actual_fitted_publications','r61_event_publications','expired_evidence']
 out={k:sum(x[k] for x in xs) for k in keys};out['qps_min']=min(x['qps'] for x in xs);out['qps_max']=max(x['qps'] for x in xs);out['qps_sequential_replay']=out['quotes']/sum(x['runtime_s'] for x in xs);out['edge_deliveries']=np.sum([x['edge_deliveries'] for x in xs],axis=0).tolist();out['edge_publications']=np.sum([x['edge_publications'] for x in xs],axis=0).tolist();out['peak_rolling_evidence']=max(x['peak_rolling_evidence'] for x in xs);out['maturity']=np.sum([x['maturity'] for x in xs],axis=0).tolist();out['grades']={}
 for k in set.intersection(*(set(x['grades']) for x in xs)):
  a=[x['grades'][k] for x in xs];v={n:sum(x['grade'][n] for x in a) for n in a[0]['grade']};g={n:sum(x[n] for x in a) for n in a[0] if n!='grade'};g.update(v);g['unique_accuracy_pct']=100*(v['correct']-v['ties'])/(v['n']-v['ties']);g['sole_zone_accuracy_pct']=100*v['exclusive_correct']/v['exclusive'];g['high_direction_pct']=100*v['high_correct']/v['high_n'];out['grades'][k]=g
 return out
def main():
 ident={}
 root=P.parent/'tl_directional_native/results/full'
 for m in range(1,10):
  a=np.memmap(P/f'results/replay/m{m:02}.dec','<i4','r').reshape(-1,8);b=np.memmap(root/f'm{m:02}.dec','<i4','r').reshape(-1,11)
  assert np.array_equal(a[:,:3],b[:,:3]),m
  ident[str(m)]={'unique_offers':len(a),'source_identities_exact':True,'parent_changes_after_gap_fix':int(np.count_nonzero(a[:,3]!=b[:,3]))}
 summary={'full':group(range(1,10)),'chronological':group(range(2,10)),'cooperation_eligible':group(range(3,10)),'held_forward_aug_sep':group([8,9]),'monthly':{str(m):group([m]) for m in range(1,10)},'identity_verification':ident,'fit_months':[1,2,6,7],'fit_quotes':32224797,'fit_valid_pairs':2761110,'earlier_oof_pairs':2086779,'actual_fit_settlements':167282}
 (P/'summary.json').write_text(json.dumps(summary,indent=2))
 for key in ['full','chronological','held_forward_aug_sep']:
  x=summary[key];print(key,[(k,round(v['unique_accuracy_pct'],4),round(v['sole_zone_accuracy_pct'],4),v['rescues'],v['damage'],v['zone_rescues'],v['zone_damage'],v['high_correct_damage']) for k,v in x['grades'].items()]);print('qps',x['qps_min'],x['qps_max'],'offers',x['offers'],'actual',x['actual_settled'])
if __name__=='__main__':main()
