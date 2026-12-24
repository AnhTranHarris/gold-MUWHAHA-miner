"""Compare bounded operational witnesses with full materialized research receipts."""
import argparse, hashlib, json, sys, subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution_event_owner'))
from grade import STABLE_SUFFIXES, TIMING, sha, summaries
ARCHIVE_ONLY=('.actual_profit','.corrective.actual_profit','.loss','.corrective.loss','.projection.npz')
p=argparse.ArgumentParser()
p.add_argument('reference',type=Path);p.add_argument('reference_tag');p.add_argument('candidate',type=Path);p.add_argument('candidate_tag');p.add_argument('--hasher',required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
r=a.reference/'lineage/native_source_graph';c=a.candidate/'lineage/native_source_graph'
checks={};zero_files=[]
for suffix in STABLE_SUFFIXES:
    ref=r/(a.reference_tag+suffix);out=c/(a.candidate_tag+suffix)
    if suffix.endswith('.json') or suffix.endswith('.account'):
        checks[suffix]=out.exists() and sha(ref)==sha(out)
        continue
    zero_files.append(not out.exists())
    if suffix in ARCHIVE_ONLY:continue
    witness=Path(str(out)+'.witness')
    if suffix=='.source_qc.npy':
        x=np.load(ref,mmap_mode='r');expected=f'{x.nbytes} {hashlib.sha256(x).hexdigest()}'
    else:expected=subprocess.check_output([a.hasher,str(ref)],text=True).strip()
    checks[suffix]=witness.exists() and witness.read_text().strip()==expected
x=summaries(a.reference,a.reference_tag);y=summaries(a.candidate,a.candidate_tag)
# Deliberate removal of raw receipts is not a semantic signal difference.
def normalize(d):
    if isinstance(d,dict):
        return {k:normalize(v) for k,v in d.items() if k != 'qc_offer_bytes'}
    if isinstance(d,list):return [normalize(v) for v in d]
    return d
semantic=[s for s in x if normalize(x[s])!=normalize(y[s])]
d={'checks':checks,'matched':sum(checks.values()),'expected':len(checks),'historical_outputs_absent':all(zero_files),'semantic_differences':semantic,'excluded_materialized_ledger_projections':ARCHIVE_ONLY,'pass':all(checks.values()) and all(zero_files) and not semantic}
a.out.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2));sys.exit(not d['pass'])
