import pathlib,json
w=pathlib.Path(__file__).resolve().parent
r=json.loads((w/'hft_lifecycle_receipt.json').read_text()); assert r['status']=='PASS'
for a in r['months']:
 assert a['original_execution_equal'] and a['original_holding_stats_equal']
 assert a['journal_kind_counts'][:2]==a['h7_original_stats'][:2]
 assert a['journal_kind_counts'][2:4]==[a['h9_original_actual'],a['h9_original_corrective']]
 assert a['journal_kind_counts'][4:]==[a['active_h7_commits'],a['active_h9_contracts']]
 assert a['pending_unread']==0
 for k in ['reciprocal','forecast_menu_recipient_edges']:
  assert all(a[k][i][j]>0 for i in range(3) for j in range(3) if i!=j)
 assert a['forecast_menu_coordinate_checks']>0 and a['early_rejections']>0
p=json.loads((w/'original_hft/hft_prefix_receipt.json').read_text());assert p['status']=='PASS'
assert all(x['max_abs_error']<=2e-6 for x in p['results'])
print('PASS: HFT lifecycle, menu and prefix receipts')
