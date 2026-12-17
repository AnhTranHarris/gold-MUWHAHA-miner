from pathlib import Path
import hashlib,json,zipfile
W=Path(__file__).resolve().parent;A=W.parent;sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
parent=A/'TL_LN01_R1_LN43_45_TEACHER_CONNECTION_20261212_DELTA.zip'
with zipfile.ZipFile(parent) as z:old=json.loads(z.read('RECONSTRUCTION_MANIFEST.json'))
h=old['member_hashes'];assert len(h)==13126
bad=[k for k,v in h.items() if not (W/k).is_file() or sha(W/k)!=v];assert not bad,bad[:10]
assert sha(A/'HybridGate_Clean_WHATIF_V5_R03_Corrected_CHECKPOINT_20261201.zip')==old['protected_archive_sha256']
files=['plerci_longitudinal_feedback.py','verify_plerci_longitudinal_feedback.py','plerci_longitudinal_feedback_receipt.json','run_plerci_longitudinal_cumulative.py','verify_plerci_native_support_recipients.py','plerci_native_support_recipient_receipt.json','verify_plerci_capital_feedback.py','plerci_capital_feedback_receipt.json','PLERCI_LONGITUDINAL_FEEDBACK_CONNECTION_RECEIPT.md','package_plerci_longitudinal_feedback.py']
assert not set(files)&set(h);n={k:sha(W/k) for k in files};m=dict(parent_delta_archive_sha256=sha(parent),parent_member_hashes=h,member_hashes={**h,**n},cumulative_members=len(h)+len(n),delta_members=files,scope='PLERCI10 matured directional feedback and original capital event contexts; PLERCI32–39 prior native branch reference support',fit_called=False,authority_changed=False,protected_archive_sha256=old['protected_archive_sha256'],limitations=['Independent whole-account teachers remain outstanding','Full cumulative replay untested','See PLERCI_LONGITUDINAL_FEEDBACK_CONNECTION_RECEIPT.md'])
p=A/'TL_PLERCI_LONGITUDINAL_FEEDBACK_CONNECTION_20261212_DELTA.zip'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for k in files:z.write(W/k,'delta/'+k)
 z.writestr('RECONSTRUCTION_MANIFEST.json',json.dumps(m,indent=2)+'\n')
with zipfile.ZipFile(p) as z:assert z.testzip() is None
print(p,p.stat().st_size,sha(p),m['cumulative_members'],flush=True)
