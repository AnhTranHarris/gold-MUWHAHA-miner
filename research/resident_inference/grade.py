"""Produce compact verification receipt from matched connected-run artifacts."""
from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent;g=here.parent/'native_source_graph'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def result(tag,log=None):
 a=json.loads((g/(tag+'.source.json')).read_text())
 keys=('quotes','chunk','offers','entries','wall_s','advance_s','advance_qps','callback_initialization_s','external_offer_rows_supplied','fit_called','retrospective_direction','paired')
 z={k:a[k] for k in keys};z['end_to_end_qps']=z['quotes']/z['wall_s']
 if log:z['native_receipt']=json.loads(next(line[9:] for line in Path(log).read_text().splitlines() if line.startswith('RESIDENT ')))
 return z
def parity(a,b):
 files=[p for p in sorted(g.glob(a+'.*')) if p.suffix!='.json']
 rows={p.name[len(a)+1:]:dict(reference=digest(p),candidate=digest(g/(b+p.name[len(a):]))) for p in files}
 return dict(artifacts=len(rows),identical=sum(v['reference']==v['candidate'] for v in rows.values()),hashes=rows)
data=dict(status='research_candidate_not_promoted',target_qps=30000,month=9,offset=5015135,
 reference=result('plane_final'),resident=result('resident30k','/tmp/resident30k.log'),
 dense=result('dense30k','/tmp/dense30k.log'),direct_qc=result('dense_qc','/tmp/denseqc.log'),
 resident_parity=parity('plane_final','resident30k'),dense_parity=parity('plane_final','dense30k'),direct_qc_parity=parity('plane_qc','dense_qc'))
if (g/'dense90k.source.json').exists():data['stress_candidate_only']=result('dense90k','/tmp/dense90k.log')
(here/'grade.json').write_text(json.dumps(data,indent=2)+'\n')
