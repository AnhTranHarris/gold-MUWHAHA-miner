"""Seal a validated candidate. Base/model pins remain unchanged."""
import json,hashlib
from pathlib import Path
b=Path(__file__).resolve().parent;p=b/'manifest.json';m=json.loads(p.read_text())
m['lineage']='5c053ec3a1606b9a694943efd12507038db5f0be'
m['candidate_status']='research_candidate_not_promoted'
m['adaptation_contract']={'horizon_ms':3600000,'age_anchor':'source fill','unresolved_max_age_ms':120000,'finite_books':['V5 likelihood','V5 local','V6–V8 adaptive native policies','R62','V13'],'V6_head':'finite residual moment estimator against frozen heads','V6_V7_bank':'calendar-neutral','V6_V8_fallback':'removed from connected owner','preview':'bounded speculative current/preceding quote transaction'}
m['source_record_contract']={'frame':'sparse_per_issued_identity','probe':'canonical_per_quote_absolute_ordinal','ttl_ms':120000,'probe_slack':'one received quote','direct_maturity':['R4','V5','V6-V8 compact labels'],'model_selection':'latest complete eligible family pinned at first received quote','session_calendar':'separate verified broker schedule','r4_finite_horizon':'not yet implemented'}
m['validation']={'status':'passed_bounded_research_QC_not_promoted','receipt':'receipts/source_records_receipt.json','quotes_in_distinct_test_segments':158000,'chunk_independence':'90k 997 vs 317 checked, 23 artifacts + 2 virtual projections exact','parent_parity':'both active segments 23 artifacts and 2 projections each','gap_test':'8000 real quotes across weekend; zero trades valid','full_population':'pending','walk_forward':'unproven'}
m['files']={str(f.relative_to(b)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in sorted(b.rglob('*')) if f.is_file() and f!=p and '__pycache__' not in f.parts}
p.write_text(json.dumps(m,indent=2)+'\n')
