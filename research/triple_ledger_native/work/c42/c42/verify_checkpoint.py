"""Independent numerical/chronological qualification for C42 diagnostic transport."""
import sys,os,json,hashlib,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent;W=D.parent/'c34/full/triple_ledger_cumulative';sys.path.insert(0,str(W));os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from ln_fusion_connection import LANES,NativeFusionHistory
from r145_source_connection import R145Source
from r132_native_connection import read_recipient_history

def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def compare(a,b,keys=None):
 with np.load(a,allow_pickle=False) as x,np.load(b,allow_pickle=False) as y:
  keys=list(x.files if keys is None else keys);n=0
  for k in keys:np.testing.assert_array_equal(x[k],y[k]);n+=x[k].size
  return dict(arrays=len(keys),coordinates=n)
core=['fills','journal','account','orders','diag','actual_profit','loss'];r={}
for m in (1,8):r[f'm{m:02}_cycle41_protected']=compare(D/f'm{m:02}_600_dynamic_37.npz',D.parent/'c41'/f'm{m:02}_witness.npz',core)
r['jan_fixed_dynamic']=compare(D/'m01_600_dynamic_37.npz',D/'m01_600_fixed_1.npz')
r['jan_combined_vs_ln']=compare(D/'m01_2400_dynamic_53.npz',D/'trajectory/m01_2400_dynamic_53.npz')
r['aug_combined_vs_ln']=compare(D/'m08_600_dynamic_37.npz',D/'v21/m08_600_dynamic_37.npz')
for m,n,chunk in ((1,2400,53),(8,900,53)):
 with np.load(D/f'm{m:02}_600_dynamic_37.npz') as a,np.load(D/f'trajectory/m{m:02}_{n}_dynamic_{chunk}.npz') as b:
  # Forecast inputs published before the original terminal frontier are immutable.
  checks=0;frames=0
  for k in ('prefill_offer','prefill_meta','prefill_geometry','prefill_frozen_reference_only'):
   short=a[k];np.testing.assert_array_equal(short,b[k][:len(short)]);checks+=short.size
   if k=='prefill_offer':frames=len(short)
  # Matured earlier lane records must be present and byte identical in extension.
  deliveries=0;coord=0;later_maturity_flags=0
  for key in LANES:
   stem='lane_'+'_'.join(map(str,key));ma=a[stem+'_meta'];mb=b[stem+'_meta'];look={tuple(x[:16]):i for i,x in enumerate(mb)};assert len(look)==len(mb)
   for i,row in enumerate(ma):
    j=look[tuple(row[:16])];deliveries+=1
    assert np.all(mb[j,16:]>=row[16:]);later_maturity_flags+=int(np.sum(mb[j,16:]!=row[16:]))
    for suffix in ('_geometry','_frozen_reference_only'):
     x,y=a[stem+suffix][i],b[stem+suffix][j];np.testing.assert_array_equal(x,y);coord+=x.size
  r[f'm{m:02}_prefix']={'prefill_frames':frames,'prefill_coordinates':checks,'mature_lane_rows':deliveries,'mature_lane_coordinates':coord,'later_label_flags_changed':later_maturity_flags}
  old=D/f'trajectory/m{m:02}_{n}_old_frontier_599.npz';oldkeys=[k for k in a.files if k.startswith('lane_')];r[f'm{m:02}_old_frontier']=compare(D/f'm{m:02}_600_dynamic_37.npz',old,oldkeys)
 # Original LN trainer must reject this diagnostic as training history.
 raw=D.parent/('c30' if m==1 else 'c33');p=D/f'trajectory/m{m:02}_{n}_dynamic_ln_diagnostic.npz';h=NativeFusionHistory([p],raw)
 try:h.history((0,0),(0,0),[m]);raise AssertionError('diagnostic accepted')
 except ValueError as e:assert 'prefix not eligible' in str(e)
 # Original V21 history reader must reject the diagnostic for training as well.
 source=R145Source(raw=raw);p=D/f'trajectory/m{m:02}_{n}_v21_forward_diagnostic.npz'
 try:read_recipient_history(p,source,'R145');raise AssertionError('diagnostic accepted')
 except ValueError as e:assert 'diagnostic history' in str(e)
 read_recipient_history(p,source,'R145',diagnostic=True)
 r[f'm{m:02}_fit_eligibility']={'LN_diagnostic_rejected':True,'V21_diagnostic_rejected':True}
# Verify original code/binary unchanged and same public symbols as prior optimized catalog.
subprocess.run(['sha256sum','-c',str(D/'protected.sha256')],check=True)
def symbols(path):return {x.split()[2] for x in subprocess.check_output(['nm','-D','--defined-only',str(path)],text=True).splitlines() if len(x.split())==3 and x.split()[1]=='T'}
a=symbols(W/'engine_aovl_triple_native_catalog_c38_o2.so');b=symbols(D/'engine_forward_ln.so');assert a==b;r['exports']={'original':len(a),'candidate':len(b),'missing':0,'added':0}
r['complete_months']=0;r['fit_called']=False;r['authority_changed']=False;r['candidate_sha256']=sha(D/'engine_forward_ln.so')
(D/'qualification_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
