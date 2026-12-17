from pathlib import Path
import json,hashlib,zipfile
W=Path(__file__).resolve().parent;A=W.parent
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
prior=A/'TL_LN26_33_CONNECTION_PART2_20261212_DELTA.zip';old=json.loads(zipfile.ZipFile(prior).read('RECONSTRUCTION_MANIFEST.json'));h=old['member_hashes'];bad=[k for k,v in h.items() if not (W/k).is_file() or sha(W/k)!=v];assert not bad,bad[:5];protected=A/'HybridGate_Clean_WHATIF_V5_R03_Corrected_CHECKPOINT_20261201.zip';assert sha(protected)==old['protected_archive_sha256'];print('verified parent',len(h),flush=True)
sources={};groups=[]
for lo,hi in [(34,35),(36,40),(41,45)]:
 files=[]
 for stage in [f'LN{x}' for x in range(lo,hi+1)]:
  d=W/'original_ln_later'/stage;man=json.loads((d/'MANIFEST.json').read_text());assert all(sha(d/k)==(v['sha256'] if isinstance(v,dict) else v) and (not isinstance(v,dict) or (d/k).stat().st_size==v['bytes']) for k,v in man.items());files.extend(str((d/k).relative_to(W)) for k in list(man)+['MANIFEST.json']);z=next(A.glob(stage+'_*.zip'));sources[stage]={'archive':z.name,'sha256':sha(z),'original_members':len(man)+1}
 groups.append(files)
new=['ln34_45_connection.py','ln34_45_policy_connection.py','ln34_45_entry_tap.cpp','ln34_45_lifecycle_tap.cpp','ln34_45_entry_tap','ln34_45_lifecycle_tap','ln34_event_clock','ln34_lifecycle','ln35_profit_scan','ln42_event_reference','ln42_hold_reference','ln43_envelope_reference','ln43_event_reference','ln44_intervention_reference','ln44_risk_reference','verify_ln34_45_connection.py','verify_ln34_45_full_connection.py','run_ln34_45_cumulative.py','build_ln34_45_policies.py','ln34_45_native_receipt.json','ln35_45_native_receipt.json','ln34_45_full_receipt.json','LN34_45_CONNECTION_RECEIPT.md','package_ln34_45.py'];groups[2]+=new
for i,files in enumerate(groups,1):
 files=sorted(set(files));assert not set(files)&set(h);n={k:sha(W/k) for k in files};m=dict(parent_delta_archive_sha256=sha(prior),parent_member_hashes=h,member_hashes={**h,**n},cumulative_members=len(h)+len(n),delta_members=files,scope=['LN34–35 original source recovery','LN36–40 original source recovery','LN41–45 source and LN34–45 bounded reference/teacher/policy connections'][i-1],fit_called=False,authority_changed=False,protected_archive_sha256=old['protected_archive_sha256'],source_receipts=sources,limitations=['See LN34_45_CONNECTION_RECEIPT.md in part 3','Bounded native reference witness; full cumulative replay and independent chronological teachers outstanding']);p=A/f'TL_LN34_45_CONNECTION_PART{i}_20261212_DELTA.zip'
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for k in files:z.write(W/k,'delta/'+k)
  z.writestr('RECONSTRUCTION_MANIFEST.json',json.dumps(m,indent=2)+'\n')
 with zipfile.ZipFile(p) as z:assert z.testzip() is None
 print(p.name,p.stat().st_size,sha(p),len(files),m['cumulative_members'],flush=True);h=m['member_hashes'];prior=p
