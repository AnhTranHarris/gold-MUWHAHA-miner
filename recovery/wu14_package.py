import json,hashlib,zipfile,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
chain=json.loads((R/'WU13_RESTORE_CHAIN.json').read_text())
chain['purpose']='Restore the protected WU08 baseline and qualified/optional WU09–WU14 engineering work. WU14 delta last. No raw quote duplication or model reconstruction.'
chain['archives'].append(dict(name='TL_WARM_LIFECYCLE_WU13_20261218_DELTA.zip',drive_id='1luzq-Gcl_7cygg7z6SfHVYmXI4nQzHMP',extract_to='.',bytes=3747864,sha256='7a1c0573cfc588610b5e9d3101cade5c1f0d734d8ee6e5d2324b556174f3bd3f'))
(R/'WU14_RESTORE_CHAIN.json').write_text(json.dumps(chain,indent=2)+'\n')
files=[W/x for x in ('launch.py','launch_wu13_parent.py','matured_witness.hpp','matured_witness.py','patch_matured_witness.py','build_matured_witness.py','engine_matured_witness.so','test_matured_witness.cpp','README_WU14.md','QC_20261218_WU14.json','GITHUB_COMMIT_WU14.txt')]
files += [R/x for x in ('WU14_RESTORE_CHAIN.json','wu14_bench.sh','wu14_finalize.py','wu14_package.py','wu14_fixture.log','wu14_build.log','wu13_bench.sh','wu05_run.sh')]
if (R/'run_approved_wu14.sh').exists():files.append(R/'run_approved_wu14.sh')
for name in json.loads((W/'QC_20261218_WU14.json').read_text())['runs']:
 p=W/name
 files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
 files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json'))
 files.append(p/'native_outputs.npz')
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
m=R/'WU14_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU14_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
 for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None
 for p in files:assert f.read(str(p))==p.read_bytes()
print(str(z.resolve()),z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest(),hashlib.md5(z.read_bytes()).hexdigest(),len(files))
