from pathlib import Path
import json,hashlib,zipfile
W=Path(__file__).resolve().parent;A=W.parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();prior=A/'TL_LN17_25_SPECIALIST_CONNECTION_20261212_DELTA.zip';old=json.loads(zipfile.ZipFile(prior).read('RECONSTRUCTION_MANIFEST.json'));h=old['member_hashes'];bad=[k for k,v in h.items() if not (W/k).is_file() or sha(W/k)!=v];assert not bad,bad[:5];protected=A/'HybridGate_Clean_WHATIF_V5_R03_Corrected_CHECKPOINT_20261201.zip';assert sha(protected)==old['protected_archive_sha256'];print('verified parent',len(h),flush=True)
sources={};groups=[]
for names in [['LN_COOP','LN26','LN27','LN28','LN29'],['LN30','LN31','LN32','LN33']]:
 files=[]
 for stage in names:
  d=W/'original_ln_later'/stage;man=json.loads((d/'MANIFEST.json').read_text());assert all(sha(d/k)==v for k,v in man.items());files.extend(str((d/k).relative_to(W)) for k in list(man)+['MANIFEST.json']);z=next(A.glob(('LN_SIX_MODEL_FORENSIC*' if stage=='LN_COOP' else stage+'_*')+'.zip'));sources[stage]={'archive':z.name,'sha256':sha(z),'original_members':len(man)+1}
 groups.append(files)
new=['ln26_29_connection.py','ln26_33_teacher_connection.py','ln33_adverse_shadow.cpp','verify_ln26_33_connection.py','verify_ln26_29_connection.py','ln26_29_native_teacher_receipt.json','ln30_33_reference_receipt.json','run_ln26_33_cumulative.py','LN26_33_CONNECTION_RECEIPT.md','package_ln26_33.py','ln26_grid_reference','ln26_r1_reference','ln27_clock_reference']+[p.name for p in W.glob('ln_later_*') if p.is_file()]
groups[1]+=new
for i,files in enumerate(groups,1):
 files=sorted(set(files));assert not set(files)&set(h);n={k:sha(W/k) for k in files};m=dict(parent_delta_archive_sha256=sha(prior),parent_member_hashes=h,member_hashes={**h,**n},cumulative_members=len(h)+len(n),delta_members=files,scope='LN26–29 original source recovery' if i==1 else 'LN26–33 bounded reference/teacher and independent adverse shadow connections',fit_called=False,authority_changed=False,protected_archive_sha256=old['protected_archive_sha256'],source_receipts=sources,limitations=['See LN26_33_CONNECTION_RECEIPT.md in part 2','Bounded focused witness; full cumulative replay and independent training populations outstanding']);p=A/f'TL_LN26_33_CONNECTION_PART{i}_20261212_DELTA.zip';
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for k in files:z.write(W/k,'delta/'+k)
  z.writestr('RECONSTRUCTION_MANIFEST.json',json.dumps(m,indent=2)+'\n')
 with zipfile.ZipFile(p) as z:assert z.testzip() is None
 print(p.name,p.stat().st_size,sha(p),len(files),m['cumulative_members'],flush=True);h=m['member_hashes'];prior=p
