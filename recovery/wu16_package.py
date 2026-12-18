import json,hashlib,zipfile,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
q=json.loads((W/'QC_20261218_WU16.json').read_text())
files=[W/x for x in ('launch.py','resident_hold.py','build_resident_projection.py','resident_projection.cpp','_resident_projection.so','test_resident_hold.py','compare_resident_hold.py','README_WU16.md','QC_20261218_WU16.json','GITHUB_COMMIT_WU16.txt')]
files += [R/x for x in ('WU16_RESTORE_CHAIN.json','wu16_profile.sh','wu16_tail.pstats','wu16_fixture.log','wu16_native_fixture.log','wu16_native_build.log','wu16_active_bench.sh','wu16_finalize.py','wu16_package.py','wu16_consolidate.py','wu16_readme.py','verify_fast_restore.py','run_approved_wu16.sh')]
for name in q['runs']:
    p=W/name
    files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
    files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json','native_outputs.npz'))
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
m=R/'WU16_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU16_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as f:
    for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
    assert f.testzip() is None
    for p in files:assert f.read(str(p))==p.read_bytes()
print(json.dumps(dict(path=str(z.resolve()),bytes=z.stat().st_size,sha256=hashlib.sha256(z.read_bytes()).hexdigest(),files=len(files))))
