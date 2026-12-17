import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import json,numpy as np
from range05_combined_learner import CombinedLearner,SIDES,ROOT
s=CombinedLearner();a=s.source_history(1);jobs=[]
for kind in ('current','phase','bilateral'):
 for recipient in SIDES:
  job=s.bind_joint(recipient,kind,[a],2);x,y,r=job['reference_arguments'].args;tx,ty,tr=job['teacher_arguments'].args;assert r==.045 and tr==.06 and y.shape==(len(x),150) and ty.shape==(len(tx),16);assert np.isfinite(x).all() and np.isfinite(y).all() and not x.flags.writeable and not ty.flags.writeable
  np.testing.assert_array_equal(ty[:,0],a['ss']==recipient[1]);jobs.append(dict(recipient=recipient,kind=kind,reference_rows=len(x),reference_width=x.shape[1],reference_targets=y.shape[1],positive_rows=len(tx),positive_width=tx.shape[1],positive_targets=ty.shape[1]))
receipt=dict(status='PASS_ORIGINAL_JOINT_FIT_ARGUMENTS',month=1,source_anchors=len(a['f']),jobs=jobs,fit_called=False,scope='original joint fit sampling and separate solver arguments; historical reference inputs only; no new fits')
(ROOT/'range05_combined_learner_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt),flush=True)
