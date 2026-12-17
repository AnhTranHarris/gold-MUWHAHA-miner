"""Read-only verified historical R61 Mode5 dependency adapter.
Never invokes calibration or fitting. Consumers must separately authorize fitting.
"""
from pathlib import Path
import hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parent
KEYS=('signed_worst','covered','formation','base','contrasts','decision_ms','maturity_ms','prediction_train_end_ms','cutoff_ms')
def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load_mode5_inputs(root=ROOT):
    root=Path(root);receipt=json.loads((root/'r61_source_recovery_receipt.json').read_text());mode=root/'original_r99/mode5';p=mode/'r61_mode5_recovered_inputs.npz';geo=mode/'source12_recovered.npz'
    if receipt['status']!='PASS_SOURCE_DOMAIN_AND_FROZEN_R51_R61_PARITY' or receipt['fit_executed'] or receipt['calibration_executed'] or receipt['authority_changed']:raise ValueError('unqualified R61 dependency')
    if digest(p)!=receipt['prior_inputs_sha256'] or digest(geo)!=receipt['source_domain_sha256']:raise ValueError('R61 dependency hash mismatch')
    with np.load(p,allow_pickle=False) as z:v={k:z[k] for k in z.files}
    n=receipt['mature_prior_inputs'];g,b,dt,mt,pt,stop=(v[k] for k in ('formation','base','decision_ms','maturity_ms','prediction_train_end_ms','cutoff_ms'))
    if v['signed_worst'].shape!=(n,2) or v['contrasts'].shape!=(n,4) or any(v[k].shape!=(n,) for k in ('fill','covered','formation','base','decision_ms','maturity_ms','prediction_train_end_ms')) or stop.ndim!=0:raise ValueError('R61 dimensions')
    if not np.issubdtype(v['signed_worst'].dtype,np.signedinteger) or np.any((g<0)|(g>3)|(b<0)|(b>1)|(v['covered']!=1)) or np.any(np.diff(v['fill'])<=0) or np.any(np.diff(dt)<0) or np.any(pt>=dt) or np.any(mt<dt) or np.any(mt>=stop) or np.any(dt+32000>=stop) or not np.isfinite(v['contrasts']).all() or int(stop)!=receipt['original_boundary_ms']:raise ValueError('R61 source or chronology')
    for a in v.values():a.setflags(write=False)
    return v

def calibration_arguments(root=ROOT):
    """Positional inputs for original calibrate_prior_loss; no invocation."""
    v=load_mode5_inputs(root);return tuple(v[k] for k in KEYS)
