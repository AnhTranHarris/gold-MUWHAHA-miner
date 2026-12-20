from pathlib import Path
import hashlib,json,re
here=Path(__file__).resolve().parent;g=here.parent/'native_source_graph'
def run(tag,log=None):
 a=json.loads((g/(tag+'.source.json')).read_text())
 k=('quotes','chunk','offers','entries','wall_s','advance_s','advance_qps','callback_initialization_s','external_offer_rows_supplied','fit_called','retrospective_direction','paired')
 z={x:a[x] for x in k};z['end_to_end_qps']=a['quotes']/a['wall_s']
 if log:
  for line in Path(log).read_text().splitlines():
   if line.startswith('EVENT_POLICY '):z['policy_work']={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
   if line.startswith('ROLLING_GEOMETRY '):z['geometry_work']=json.loads(line.split(' ',1)[1])
   if line.startswith('UNION_WORK '):z['union_work']=json.loads(line.split(' ',1)[1])
   if line.startswith('RESIDENT '):z['resident']=json.loads(line.split(' ',1)[1])
 return z
def parity(a,b):
 f=sorted(p for p in g.glob(a+'.*') if p.suffix!='.json')
 hashes={p.name[len(a)+1:]:[hashlib.sha256(x.read_bytes()).hexdigest() for x in (p,g/(b+p.name[len(a):]))] for p in f}
 return dict(artifacts=len(f),identical=sum(x[0]==x[1] for x in hashes.values()),hashes=hashes)
data=dict(status='research_candidate_not_promoted',target_qps=30000,month=9,offset=5015135,
 parent30k=run('dense30k'),parent90k=run('dense90k'),policy_only90k=run('event90k','/tmp/event90k.log'),
 policy_direct_qc=run('event_qc','/tmp/event_qc.log'),geometry30k=run('geometry30k','/tmp/geometry30k.log'),
 combined30k=run('event_full30k','/tmp/event_full30k.log'),combined90k=run('event_full90k','/tmp/event_full90k.log'),
 direct_geometry=Path('/tmp/geometry_test.log').read_text(),direct_views=Path('/tmp/view_test.log').read_text(),direct_union=Path('/tmp/union_test.log').read_text(),
 parity30k=parity('dense30k','event_full30k'),parity90k=parity('dense90k','event_full90k'),direct_qc_parity=parity('plane_qc','event_qc'))
if (g/'event_cap30k.source.json').exists():
 data['experimental_one_hour']=run('event_cap30k','/tmp/event_cap30k.log');data['changed_horizon_artifacts']=parity('event_full30k','event_cap30k')
(here/'grade.json').write_text(json.dumps(data,indent=2)+'\n')
