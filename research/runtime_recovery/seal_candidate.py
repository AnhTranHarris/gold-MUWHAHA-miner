"""Seal a validated candidate. Base/model pins remain unchanged."""
import json,hashlib
from pathlib import Path
b=Path(__file__).resolve().parent;p=b/'manifest.json';m=json.loads(p.read_text())
m['lineage']='4970d51b28b461835865402e7759e82b183da79b'
m['candidate_status']='research_candidate_not_promoted'
m['adaptation_contract']={'horizon_ms':3600000,'age_anchor':'source fill','unresolved_max_age_ms':120000,'finite_books':['V5 likelihood','V5 local','V6–V8 adaptive native policies','R62','V13'],'V6_head':'finite residual moment estimator against frozen heads','V6_V7_bank':'calendar-neutral','V6_V8_fallback':'removed from connected owner','preview':'bounded speculative current/preceding quote transaction'}
m['validation']={'status':'passed_bounded_research_QC_not_promoted','receipt':'receipts/v6_v8_finite_receipt.json','quotes_in_distinct_test_segments':150000,'chunk_independence':'90k 997 vs 317 checked, 23 artifacts + 2 virtual projections exact','full_population':'pending','walk_forward':'unproven'}
m['files']={str(f.relative_to(b)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in sorted(b.rglob('*')) if f.is_file() and f!=p and '__pycache__' not in f.parts}
p.write_text(json.dumps(m,indent=2)+'\n')
