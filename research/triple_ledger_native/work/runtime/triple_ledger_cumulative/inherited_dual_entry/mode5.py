"""Executable R61 loss calibration handoff for the next authorized training phase.
This module never trains at import. The ordinary runner consumes an explicitly
provided independently calibrated artifact; no profit switches are copied.
"""
from pathlib import Path
import inspect,json
import numpy as np
from r61_mode5_connection import calibration_arguments,digest
from original_r99.loss_mode5 import calibrate_prior_loss,legacy_switches
W=Path(__file__).resolve().parents[1]
SOURCE=W/'original_r99/mode5/r61_mode5_recovered_inputs.npz'
MODEL=W/'original_r99/frozen_loss_models/r61_loss_heads.npz'

def training_job():
    args=calibration_arguments();return calibrate_prior_loss,inspect.signature(calibrate_prior_loss).bind(*args)

def train_to_file(output,*,authorized=False):
    """Only call during explicitly authorized training, never assembly."""
    if not authorized:raise PermissionError('independent Mode5 calibration is a training operation')
    fn,args=training_job();output=Path(output)
    if output.exists() or output.with_suffix('.json').exists():raise FileExistsError('preserve prior calibration')
    table=fn(*args.args);cutoff=int(args.arguments['cutoff_ms']);np.savez_compressed(output,table=table,trained_before_ms=np.int64(cutoff));r=dict(kind='independent-loss-mode5-calibration',source_sha256=digest(SOURCE),loss_r61_model_sha256=digest(MODEL),data_sha256=digest(output),trained_before_ms=cutoff,source_rows=len(args.arguments['formation']),original_calibration=True);output.with_suffix('.json').write_text(json.dumps(r,indent=2)+'\n');return r

def load_table(path,model_sha):
    path=Path(path);r=json.loads(path.with_suffix('.json').read_text());boundary=int(json.loads((W/'r61_source_recovery_receipt.json').read_text())['original_boundary_ms'])
    if r.get('kind')!='independent-loss-mode5-calibration' or r.get('source_sha256')!=digest(SOURCE) or r.get('loss_r61_model_sha256')!=model_sha or model_sha!=digest(MODEL) or r.get('data_sha256')!=digest(path) or r.get('trained_before_ms')!=boundary or r.get('original_calibration') is not True:raise ValueError('unverified independent loss calibration')
    with np.load(path,allow_pickle=False) as z:
        table=z['table'];cutoff=int(z['trained_before_ms'])
    if cutoff!=boundary:raise ValueError('wrong calibration cutoff')
    # Original apply validates table even for an empty eligible domain.
    legacy_switches(np.empty((0,4),'f4'),np.empty(0,'i1'),np.empty(0,bool),table)
    return table,cutoff,r

def apply_table(advice,group,available,fit,decision_ms,table,cutoff):
    sc=advice[:,0,5:9];eligible=(available==1)&(decision_ms>cutoff)&np.isfinite(sc).all(1)&(group>=0)&(group<=3)
    switches=legacy_switches(sc,group,eligible,table)
    return switches,eligible.astype('u1'),np.maximum(fit,cutoff).astype('i8')
