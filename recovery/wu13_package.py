import json,hashlib,zipfile,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
chain=json.loads((R/'WU12_RESTORE_CHAIN.json').read_text())
chain['purpose']='Restore WU08 protected baseline and optional WU09–WU13 candidates. WU13 delta last. No raw quote duplication or model reconstruction.'
chain['archives'].append(dict(name='TL_WARM_LIFECYCLE_WU12_20261218_DELTA.zip',drive_id='18gaSA9p-jJ0V1EVNxwdMGACP8OnsG2hW',extract_to='.',bytes=2519777,sha256='7da67f417e504125d669c77f45a87ac7f21dff3fcfcd6da16c7cebe62b1b89df'))
(R/'WU13_RESTORE_CHAIN.json').write_text(json.dumps(chain,indent=2)+'\n')
files=[W/x for x in ('launch.py','launch_wu12_parent.py','dependency_groups.hpp','dependency_groups.py','patch_dependency_groups.py','build_dependency_groups.py','engine_dependency_groups.so','test_dependency_groups.cpp','README_WU13.md','QC_20261218_WU13.json','GITHUB_COMMIT_WU13.txt')]
files += [R/x for x in ('WU13_RESTORE_CHAIN.json','wu13_bench.sh','run_approved_wu13.sh','wu13_finalize.py','wu13_package.py','wu05_run.sh','wu13_group_fixture.log','wu13_build.log','wu13_verify_init_failed.log','wu13_verify_binding_failed.log')]
for name in json.loads((W/'QC_20261218_WU13.json').read_text())['runs']:
 p=W/name
 files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
 files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json'))
 files.append(p/'native_outputs.npz')
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
m=R/'WU13_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU13_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
 for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None
 for p in files:assert f.read(str(p))==p.read_bytes()
print(str(z.resolve()),z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest(),hashlib.md5(z.read_bytes()).hexdigest(),len(files))
