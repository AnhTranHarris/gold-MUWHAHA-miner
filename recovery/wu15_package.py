import json,hashlib,zipfile,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
chain=json.loads((R/'WU14_RESTORE_CHAIN.json').read_text())
chain['purpose']='Restore the protected WU08 baseline and qualified/optional WU09–WU15 engineering work. WU15 delta last. No raw quote duplication or model reconstruction.'
chain['archives'].append(dict(name='TL_WARM_LIFECYCLE_WU14_20261218_DELTA.zip',drive_id='14da0MfHGG_SlXT8RDR-lAEkeFvx2CFnC',extract_to='.',bytes=3759798,sha256='20075688207c37db0335e2f6fe025aae498f7833c6361fcb5c9a5b8c15e2716e'))
(R/'WU15_RESTORE_CHAIN.json').write_text(json.dumps(chain,indent=2)+'\n')
files=[W/x for x in ('launch.py','launch_wu14_parent.py','matured_trajectory.hpp','matured_trajectory.py','patch_matured_trajectory.py','build_matured_trajectory.py','engine_matured_trajectory.so','test_matured_trajectory.cpp','README_WU15.md','QC_20261218_WU15.json','patch_matured_trajectory_selective.py','build_matured_trajectory_selective.py','engine_matured_trajectory_selective.so','matured_trajectory_selective.py','test_matured_trajectory_selective.cpp','GITHUB_COMMIT_WU15.txt')]
files += [R/x for x in ('WU15_RESTORE_CHAIN.json','wu15_bench.sh','wu15_finalize.py','wu15_package.py','wu15_fixture.log','wu15_build.log','wu15_selective_fixture.log','wu15_selective_build.log','wu14_bench.sh','wu13_bench.sh','wu05_run.sh')]
if (R/'run_approved_wu15.sh').exists():files.append(R/'run_approved_wu15.sh')
for name in json.loads((W/'QC_20261218_WU15.json').read_text())['runs']:
 p=W/name
 files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
 files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json'))
 files.append(p/'native_outputs.npz')
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
m=R/'WU15_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU15_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
 for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None
 for p in files:assert f.read(str(p))==p.read_bytes()
print(str(z.resolve()),z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest(),hashlib.md5(z.read_bytes()).hexdigest(),len(files))
