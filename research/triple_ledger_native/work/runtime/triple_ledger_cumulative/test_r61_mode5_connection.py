import ast,inspect, tempfile,shutil,json
from pathlib import Path
import numpy as np
from r61_mode5_connection import ROOT,KEYS,load_mode5_inputs,calibration_arguments
v=load_mode5_inputs();args=calibration_arguments();src=ROOT/'original_r99/loss_mode5.py';env={'np':np};exec(compile(ast.Module(body=[f for f in ast.parse(src.read_text()).body if isinstance(f,ast.FunctionDef) and f.name=='calibrate_prior_loss'],type_ignores=[]),str(src),'exec'),env);inspect.signature(env['calibrate_prior_loss']).bind(*args);assert all(not a.flags.writeable for a in args);p=ROOT/'original_r99/mode5';old=np.load(p/'r61_mode5_prior_inputs.npz');
for k in KEYS:
 if k=='contrasts':np.testing.assert_allclose(v[k],old[k],rtol=2e-5,atol=2e-5)
 else:np.testing.assert_array_equal(v[k],old[k])
with tempfile.TemporaryDirectory() as d:
 t=Path(d);(t/'original_r99/mode5').mkdir(parents=True);shutil.copy(ROOT/'r61_source_recovery_receipt.json',t);shutil.copy(p/'source12_recovered.npz',t/'original_r99/mode5');q=t/'original_r99/mode5/r61_mode5_recovered_inputs.npz';shutil.copy(p/q.name,q)
 assert len(load_mode5_inputs(t)['fill'])==23296
 with q.open('ab') as f:f.write(b'X')
 try:load_mode5_inputs(t)
 except ValueError as exc:assert 'hash mismatch' in str(exc)
 else:raise AssertionError('tampering accepted')
print('PASS immutable historical input adapter, exact original signature, chronology, hash-tamper rejection; no calibration')
(ROOT/'r61_mode5_connection_receipt.json').write_text(json.dumps(dict(status='PASS_READ_ONLY_CALIBRATION_INPUT_CONNECTION',rows=len(v['fill']),contract_arguments=len(args),tamper_rejected=True,calibration_invoked=False,fit_invoked=False),indent=2)+'\n')
