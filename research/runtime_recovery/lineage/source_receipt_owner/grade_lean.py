"""Compare lean replay to a full reference without conflating diagnostics with trading."""
import argparse,sys,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'execution_event_owner'))
from grade import STABLE_SUFFIXES,TIMING,sha,plateau
p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--reference-tag',required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--candidate-tag',required=True);p.add_argument('--log',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
A=a.reference/'lineage/native_source_graph';B=a.candidate/'lineage/native_source_graph';x=a.reference_tag;y=a.candidate_tag
omit={'.r61','.h06','.pred'}
matched={s:sha(A/(x+s))==sha(B/(y+s)) for s in STABLE_SUFFIXES if s not in omit}
# Pred rows keep original decision identity and chosen side; only the final
# diagnostic basis fingerprint must vanish. Verify exact row order/all fields.
u=np.memmap(A/(x+'.pred'),'<i8','r').reshape(-1,6);v=np.memmap(B/(y+'.pred'),'<i8','r').reshape(-1,6)
pred_eq=u.shape==v.shape and np.array_equal(u[:,:5],v[:,:5]) and bool(np.all(v[:,5]==0))
empty={s:(B/(y+s)).stat().st_size==0 for s in ('.r61','.h06')}
diffs={};summary={}
for s,t in TIMING.items():
 u=json.loads((A/(x+s)).read_text());v=json.loads((B/(y+s)).read_text());skip=set(t)
 if s=='.json':skip|={'r61_packets','research_h06_and_basis_hash','h06_side_frames','h06_actual_frames','h06_censored'};summary={'reference':u,'candidate':v}
 d={k:(u.get(k),v.get(k)) for k in set(u)|set(v) if k not in skip and u.get(k)!=v.get(k)}
 if d:diffs[s]=d
result={'exact_non_diagnostic_artifacts':sum(matched.values()),'expected_non_diagnostic_artifacts':len(matched),'different':[s for s,b in matched.items() if not b],'decision_stream_exact_excluding_basis_hash':pred_eq,'diagnostic_outputs_empty':empty,'non_diagnostic_summary_differences':diffs,'summary':summary,'pass':all(matched.values()) and pred_eq and all(empty.values()) and not diffs}
if a.log:result['plateau']=plateau(a.log)
a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('plateau','summary')},indent=2));sys.exit(0 if result['pass'] else 1)
