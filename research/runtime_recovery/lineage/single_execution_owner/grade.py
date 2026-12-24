"""Engineering QC; source-specific provenance and complete actual coverage."""
from pathlib import Path
import json,hashlib,sys,os
import numpy as np
d=Path(__file__).resolve().parent;g=d.parent/'native_source_graph'
def load(tag,ext):return json.loads((g/f'{tag}.{ext}.json').read_text())
def raw(tag,ext,width):return np.fromfile(g/f'{tag}.{ext}',dtype='<i8').reshape(-1,width)
def grade(tag):
 o=load(tag,'owner');s=load(tag,'source');r=json.loads((g/f'{tag}.json').read_text());p=load(tag,'protection');roll=load(tag,'rolling')
 window=load(tag,'ledger_window')
 assert window['quote_limit']==1200 and window['normal_benchmark']==550
 assert 0<=window['resident']<=window['peak']<=window['quote_limit']
 assert window['time_retired']+window['count_retired']+window['resident']==r['quotes']
 assert window['censored_outside_window']>=0
 if os.getenv('TL_OPERATIONAL_REPLAY')=='1':
  paired=load(tag,'paired')
  assert r['entries']==o['projected_actual_fills']+o['broad_only_actual_fills']
  assert s['entries']==o['projected_actual_fills']
  assert paired['source_rows']==s['offers']==o['canonical_book_view_deliveries']
  assert paired['observer_fills']>=paired['observer_settled']
  assert 0<=r['entries']-r['settled']<=1 and p['max_open']<=1
  assert o['completion_status']==0 and not o['independent_source_execution']
  assert roll['actual'][0]==roll['actual'][1] and r['quotes']==s['quotes']==o['quotes']
  assert not s['fit_called'] and not s['retrospective_direction'] and not s['external_offer_rows_supplied']
  for ext in ('actual_profit','loss','corrective.actual_profit','corrective.loss','projection.npz','source_qc.npy','orders','corrective.orders','lifecycle','hft','peer','pred','r61','h06','plerci','release','trail'):
   assert not (g/f'{tag}.{ext}').exists(),ext
  return dict(quotes=r['quotes'],wall_s=s['wall_s'],end_to_end_qps=r['quotes']/s['wall_s'],source_offers=s['offers'],fills=r['entries'],settlements=r['settled'],source_projection=s['entries'],rolling=roll,max_open=p['max_open'],historical_rows_exported=False,matched_book_columns=None,operational=True,ledger_window=window)
 a,b=raw(tag,'actual_profit',23),raw(tag,'loss',23);ev=raw(tag,'lifecycle',9)
 sa=np.load(g/f'{tag}.projection.npz')
 na=sa['actual_profit'];nl=sa['loss'];source=np.load(g/f'{tag}.source_qc.npy')
 assert len(a)==len(b)==r['entries']==o['projected_actual_fills']+o['broad_only_actual_fills']
 assert len(na)==len(nl)==o['projected_actual_fills']==s['entries']
 assert len(source)==s['offers']==o['canonical_book_view_deliveries']
 np.testing.assert_array_equal(a[:,:13],b[:,:13]);np.testing.assert_array_equal(na[:,:13],nl[:,:13])
 # One actual position, no independent fills or duplicate settlement.
 active={};fills={};settles=0
 for e in ev:
  id,fill,decision,j,t,side,units,cash,kind=map(int,e)
  assert j>=fill>decision and fill==decision+1 and side in (0,1)
  if kind==1:
   assert not active and id not in fills and j==fill
   active[id]=e;fills[id]=e
  else:
   assert kind==2 and id in active and j>fill
   del active[id];settles+=1
 assert len(fills)==len(a) and settles==r['settled'] and len(active)<=1 and p['max_open']<=1
 # For every source-projected anchor, compare all 23 columns of BOTH
 # books, not only realized cash. Broad-only records have no fake R99 ID.
 ai={int(x[0]):i for i,x in enumerate(a)};sf=set(int(x[0])+1 for x in source)
 expected=set(ai)&sf
 assert set(map(int,na[:,0]))==expected
 for i,x in enumerate(na):
  k=ai[int(x[0])]
  np.testing.assert_array_equal(x,a[k]);np.testing.assert_array_equal(nl[i],b[k])
 assert o['completion_status']==0 and not o['independent_source_execution']
 assert roll['actual'][0]==roll['actual'][1]
 assert r['quotes']==s['quotes']==o['quotes']
 return dict(quotes=r['quotes'],wall_s=s['wall_s'],end_to_end_qps=r['quotes']/s['wall_s'],native_owner_step_s=o['native_owner_step_s'],source_offers=s['offers'],source_selected=r.get('source_selected',s['paired']['source_selected']),total_issued=r['issued'],fills=len(a),settlements=settles,source_projection=len(na),broad_only=o['broad_only_actual_fills'],canonical_views=o['canonical_book_view_deliveries'],matched_book_columns=len(na)*46,rolling=roll,max_open=p['max_open'],observer_fills=s['paired']['observer_fills'],observer_settled=s['paired']['observer_settled'],fit_called=s['fit_called'],future_direction=s['retrospective_direction'],external_historical_offers=s['external_offer_rows_supplied'])
def compare(a,b):
 # All full native research outputs (not volatile timing receipts)
 files=['orders','actual_profit','loss','account','lifecycle','h06','hft','peer','pred','r61','plerci','release','trail','corrective.orders','corrective.actual_profit','corrective.loss','corrective.account','corrective.lifecycle','corrective.hft','corrective.plerci','corrective.release','corrective.trail','source_qc.npy']
 hashes={}
 for ext in files:
  x=g/f'{a}.{ext}';y=g/f'{b}.{ext}'
  hx=hashlib.sha256(x.read_bytes()).hexdigest();hy=hashlib.sha256(y.read_bytes()).hexdigest()
  assert hx==hy,ext
  hashes[ext]=hx
 for k in ('actual_profit','loss'):
  np.testing.assert_array_equal(np.load(g/f'{a}.projection.npz')[k],np.load(g/f'{b}.projection.npz')[k])
 return hashes
if __name__=='__main__':
 tags=sys.argv[1:];results={tag:grade(tag) for tag in tags}
 parity=compare(tags[0],tags[1]) if len(tags)>1 else {}
 result=dict(status='research_candidate_not_promoted',target_qps=30000,exact_chunk_artifacts=len(parity),artifact_sha256=parity,runs=results,notes='R03, one-hour geometry and native union; no fitting; no synthetic source ID; full receiver books plus matched R99 projection. Scope deliberately differs from old second simulated account.')
 (d/'grade.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k!='artifact_sha256'},indent=2))
