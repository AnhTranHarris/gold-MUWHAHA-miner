import pathlib,json,csv
P=pathlib.Path(__file__).resolve().parent
report={}
for name in ['linear','forest','full']:
 files=sorted((P/'results'/name).glob('m*.json'));a=[json.loads(f.read_text()) for f in files]
 assert len(a)==9 and sum(x['quotes'] for x in a)==71794750
 def aggregate(rows):
  keys=['quotes','offers','entries','closed','wins','losses','net','gross_profit','gross_loss','runtime_s','shadow_n','shadow_correct']
  d={k:sum(x[k] for x in rows) for k in keys};d['qps']=d['quotes']/d['runtime_s'];d['win_rate']=d['wins']/max(1,d['closed']);d['shadow_accuracy']=d['shadow_correct']/max(1,d['shadow_n']);return d
 report[name]={'all':aggregate(a),'jan_feb_in_sample':aggregate(a[:2]),'mar_sep_frozen_historical':aggregate(a[2:]),'aug_sep_four_month_model':aggregate(a[7:]),'monthly':a}
report['quality_decision']='RESEARCH ONLY — NO PROMOTION. Throughput passes; trade volume, out-of-time profitability, full inherited intelligence parity do not.'
report['qc']=json.loads((P/'results/qc/receipt.json').read_text())
report['standalone_april']=json.loads((P/'results/qc/april_standalone.json').read_text())
(P/'results/grade.json').write_text(json.dumps(report,indent=2))
with (P/'results/monthly.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['month','quotes','offers','entries','closed','wins','net_usd','max_drawdown_usd','runtime_s','quotes_per_second','admitted_shadow_correct','admitted_shadow_n','scope'])
 for i,a in enumerate(report['full']['monthly'],1):w.writerow([i,a['quotes'],a['offers'],a['entries'],a['closed'],a['wins'],a['net'],a['max_drawdown'],a['runtime_s'],a['qps'],a['admitted_shadow_correct'],a['admitted_shadow_n'],'in-sample' if i<=2 else 'frozen historical; not untouched'])
print(json.dumps({k:{'all':v['all'],'mar_sep':v['mar_sep_frozen_historical']} for k,v in report.items() if k in ['linear','forest','full']},indent=1))
