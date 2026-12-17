from pathlib import Path
import json,hashlib,zipfile
from build_ln01_r1_connection import ARCHIVES,PINS
W=Path(__file__).resolve().parent;A=W.parent
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
parent=A/'TL_LN34_45_CONNECTION_PART3_20261212_DELTA.zip'
with zipfile.ZipFile(parent) as z:old=json.loads(z.read('RECONSTRUCTION_MANIFEST.json'))
h=old['member_hashes'];bad=[k for k,v in h.items() if not (W/k).is_file() or sha(W/k)!=v];assert not bad,bad[:10];print('verified parent',len(h),flush=True)
protected=A/'HybridGate_Clean_WHATIF_V5_R03_Corrected_CHECKPOINT_20261201.zip';assert sha(protected)==old['protected_archive_sha256']
original=[];sources={}
for tag,name in ARCHIVES.items():
 z=A/name;assert sha(z)==PINS[tag];root=W/'original_ln/original'/tag
 with zipfile.ZipFile(z) as a:
  man=json.loads(a.read('MANIFEST.json'));assert set(a.namelist())==set(man)|{'MANIFEST.json'}
  for name,v in man.items():assert sha(root/name)==(v if isinstance(v,str) else v['sha256'])
  for name in a.namelist():
   k=str((root/name).relative_to(W));assert (root/name).read_bytes()==a.read(name)
   if k not in h:original.append(k)
  sources[tag]=dict(archive=z.name,sha256=sha(z),members=len(a.namelist()))
new=['build_ln01_r1_connection.py','ln01_recipient_tap.cpp','ln01_recipient_tap','ln01_source_scan','ln01_source_run','ln01_source_portfolio','ln01_source_verify','ln_r1_source_rebuild','ln01_r1_connection.py','verify_ln01_r1_connection.py','ln01_r1_native_receipt.json','run_ln01_r1_cumulative.py','build_ln43_44_teacher_connection.py','ln43_original_teacher_scan','ln43_original_event_sample','ln43_event_teacher_path_tap.cpp','ln43_event_teacher_path_tap','ln44_teacher_path_tap.cpp','ln44_teacher_path_tap','ln43_44_teacher_connection.py','verify_ln43_44_teacher_connection.py','ln43_44_teacher_receipt.json','ln45_original_sequence','ln45_fold_connection.py','verify_ln45_fold_connection.py','ln45_fold_connection_receipt.json','run_ln01_r1_ln4345_cumulative.py','LN01_R1_LN43_45_CONNECTION_RECEIPT.md','package_ln01_r1_ln43_45.py']
files=sorted(set(original+new));assert not set(files)&set(h);n={k:sha(W/k) for k in files};m=dict(parent_delta_archive_sha256=sha(parent),parent_member_hashes=h,member_hashes={**h,**n},cumulative_members=len(h)+len(n),delta_members=files,source_receipts=sources,scope='LN01/R1 and LN43–45 bounded source reference/teacher connections',fit_called=False,authority_changed=False,protected_archive_sha256=old['protected_archive_sha256'],limitations=['See LN01_R1_LN43_45_CONNECTION_RECEIPT.md','No complete independent chronological teachers or active cumulative qualification'])
p=A/'TL_LN01_R1_LN43_45_TEACHER_CONNECTION_20261212_DELTA.zip'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for k in files:z.write(W/k,'delta/'+k)
 z.writestr('RECONSTRUCTION_MANIFEST.json',json.dumps(m,indent=2)+'\n')
with zipfile.ZipFile(p) as z:assert z.testzip() is None
print(p,p.stat().st_size,sha(p),len(original),len(new),m['cumulative_members'],flush=True)
