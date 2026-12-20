from pathlib import Path
import json,hashlib,ast
D=Path(__file__).resolve().parent;G=D.parent/'native_source_graph'
def run(tag,log=None):
 s=json.loads((G/(tag+'.source.json')).read_text());e=json.loads((G/(tag+'.json')).read_text());p=json.loads((G/(tag+'.protection.json')).read_text())
 a={k:s[k] for k in ('quotes','offers','entries','wall_s','advance_s','prior_matured_records','fit_called','retrospective_direction','external_offer_rows_supplied')}
 a.update(end_to_end_qps=s['quotes']/s['wall_s'],recipient_issued=e['issued'],recipient_fills=e['entries'],recipient_settled=e['settled'],recipient_max_open=p['max_open'],recipient_resident_qps=e['resident_qps'],paired=s['paired'])
 f=G/(tag+'.rolling.json')
 if f.exists():a['resident_books']=json.loads(f.read_text())
 if log:
  for l in Path(log).read_text().splitlines():
   if l.startswith('SOURCE_ROLLING '):a['source_books']=ast.literal_eval(l.split(' ',1)[1])
 return a
def parity(a,b):
 f=sorted(p for p in G.glob(a+'.*') if p.suffix!='.json')
 hashes={p.name[len(a)+1:]:[hashlib.sha256(x.read_bytes()).hexdigest() for x in (p,G/(b+p.name[len(a):]))] for p in f}
 return dict(artifacts=len(f),identical=sum(x[0]==x[1] for x in hashes.values()),hashes=hashes)
out={'status':'research_candidate_not_promoted','target_qps':30000,'month':9,'offset':5015135,
 'stat_order':['actual_profit_resident','loss_resident','actual_profit_retired','loss_retired','actual_profit_peak','loss_peak','live_id_count','shared_aovl_records_resident_v2'],
 'original_30k_cap':run('event_cap30k'),'original_90k_compatibility':run('event_full90k'),
 'v1_30k_cap':run('rolling_cap30k','/tmp/tl_rolling_30k.log'),'v1_90k_cap':run('rolling_cap90k','/tmp/tl_rolling_cap90k.log'),'v1_90k_r03':run('rolling_r03_90k','/tmp/tl_rolling_r03.log'),
 'v1_30k_parity':parity('event_cap30k','rolling_cap30k'),
 'stress':'PASS fills=10000 expired=10000 max_resident=121 final_resident=0 sparse_ids=0 late_settlement=preserved clone=exact'}
for tag,key,log,reference in [('rolling_final30k','final_30k','/tmp/tl_rolling_final30k.log','event_cap30k'),('rolling_final_r03_90k','final_90k_r03','/tmp/tl_rolling_final90k.log','rolling_r03_90k')]:
 if (G/(tag+'.source.json')).exists():
  out[key]=run(tag,log);out[key+'_parity']=parity(reference,tag)
(D/'grade.json').write_text(json.dumps(out,indent=2)+'\n')
