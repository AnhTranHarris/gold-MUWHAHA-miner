import json,hashlib,zipfile,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
chain=json.loads((R/'WU11_RESTORE_CHAIN.json').read_text())
chain['purpose']='Restore WU08 baseline and optional WU09–WU12 candidates; WU12 delta last. No raw quote duplication or model reconstruction.'
chain['archives'].append(dict(name='TL_WARM_LIFECYCLE_WU11_20261218_DELTA.zip',drive_id='13TGUG2Y-ooUpsY4PbA6iVp_SDyuKTSzd',extract_to='.',bytes=3257493,sha256='c8eb0729be7600777753708a42ee691833c708d2636d03d6c355c5b3369e6d3a'))
(R/'WU12_RESTORE_CHAIN.json').write_text(json.dumps(chain,indent=2)+'\n')
files=[W/x for x in ('launch.py','launch_wu11_parent.py','specialist_math.cpp','specialist_math.py','_specialist_math.so','test_specialist_math.py','test_v21_renewal_math.py','README_WU12.md','QC_20261218_WU12.json','GITHUB_COMMIT_WU12.txt')]
files += [R/x for x in ('WU12_RESTORE_CHAIN.json','wu12_bench.sh','wu12_thread_test.sh','wu12_finalize.py','wu12_package.py','wu05_run.sh','wu12_cluster_fixture.log','wu12_renewal_fixture.log','wu12_bench.log')]
for name in json.loads((W/'QC_20261218_WU12.json').read_text())['runs']:
 p=W/name
 files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
 files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json'))
 if name in ('wu12_control','wu12_candidate','wu12_verify','wu12_threads4'):files.append(p/'native_outputs.npz')
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
m=R/'WU12_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU12_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
 for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None
 for p in files:assert f.read(str(p))==p.read_bytes()
print(str(z.resolve()),z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest(),hashlib.md5(z.read_bytes()).hexdigest(),len(files))
