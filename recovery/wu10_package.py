import json,hashlib,zipfile,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
chain=json.loads((R/'WU09_RESTORE_CHAIN.json').read_text())
chain['purpose']='Restore WU08 approved runtime and optional WU09/WU10 candidates; WU10 delta last. No raw quote duplication or model reconstruction.'
chain['archives'].append(dict(name='TL_WARM_LIFECYCLE_WU09_20261218_DELTA.zip',drive_id='1OYAtfeYxX-2EtnRJyH9NnnoNeKq6xw5k',extract_to='.',bytes=1503565,sha256='60426472ff449c2e4cd6dce41a6dd6315122f9dd30117a3d7159a69a640340c3'))
(R/'WU10_RESTORE_CHAIN.json').write_text(json.dumps(chain,indent=2)+'\n')
files=[W/x for x in ('launch.py','launch_wu09_parent.py','menu_efficiency.py','menu_efficiency_wu09_parent.py','formation_reuse.py','formation_reuse_wu09_parent.py','observer_schedule.cpp','observer_schedule.py','_observer_schedule.so','native_pointer.cpp','pointer_transport.py','_native_pointer.so','test_observer_transport.py','README_WU10.md','QC_20261218_WU10.json','GITHUB_COMMIT_WU10.txt')]
files += [R/x for x in ('WU10_RESTORE_CHAIN.json','wu10_finalize.py','wu10_package.py','wu05_run.sh','wu10_fixture.log','wu10_profile_summary.json')]
for name in ('wu10_control','wu10_control_repeat','wu10_candidate','wu10_pointer_final','wu10_verify','wu10_profile'):
 p=W/name
 if not (p/'receipt.json').exists():continue
 files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
 files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json'))
 if name in ('wu10_control','wu10_candidate','wu10_pointer_final','wu10_verify'):files.append(p/'native_outputs.npz')
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
m=R/'WU10_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU10_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
 for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None
 for p in files:assert f.read(str(p))==p.read_bytes()
print(str(z.resolve()),z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest(),hashlib.md5(z.read_bytes()).hexdigest(),len(files))
