import json,numpy as np,tempfile,pathlib
from ln_fusion_connection import *
from range05_source import QT
recovered=recover_archive();witness=archived_witness();q=np.memmap(ROOT/'quotes.bin',QT,'r');z=np.load(ROOT/'ln_reference_capture.npz');c=FusionConsumer();hist={};jobs=[]
for b in range(3):
 h=scan_reference(q,1,b,z[f'book{b}_refs'],z[f'book{b}_maturity'],len(q)-1,sha(ROOT/'quotes.bin'))
 np.testing.assert_array_equal(h.decision,z[f'book{b}_ln15_clock']);np.testing.assert_array_equal(np.column_stack([h.ln15[k] for k in ('y','w','on','barrier')]),z[f'book{b}_ln15_labels']);np.testing.assert_array_equal(np.column_stack([h.r1[k] for k in ('y','w')]),z[f'book{b}_ln04_labels']);hist[b]=h
with tempfile.TemporaryDirectory() as td:
 for recipient in SIDES:
  for teacher in [recipient,*[s for s in SIDES if s[0]!=recipient[0]]]:
   h=hist[teacher[0]];a=c.tree_jobs(recipient,teacher,[h],diagnostic=True);r=c.r1_arguments(recipient,teacher,[h],pathlib.Path(td)/f'{recipient[0]}_{recipient[1]}_{teacher[0]}_{teacher[1]}',diagnostic=True);jobs.append(dict(recipient=recipient,teacher=teacher,tree_heads=len(a),r1_heads=2,reference_rows=len(h.ln15),r1_rows=r['rows']))
   assert len(a)==9
   try:c.fold_plan(recipient,teacher,[h])
   except ValueError:pass
   else:raise AssertionError('prefix used as complete fold')
receipt=dict(status='PASS_LN_ORIGINAL_REFERENCE_AND_FUSION_READINESS',archived_witness=witness,reference_rows={b:len(h.ln15) for b,h in hist.items()},jobs=jobs,fit_called=False,scope='original prior native January reference capture, exact scanner regeneration and fit signatures; frozen archive witness is separate from future six-specialist OOF')
(ROOT/'ln_fusion_connection_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k!='jobs'}));print('recipient jobs',len(jobs),'heads',sum(x['tree_heads']+x['r1_heads'] for x in jobs))
