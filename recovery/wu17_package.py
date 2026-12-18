import hashlib,json,pathlib,zipfile
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
q=json.loads((W/'QC_20261218_WU17.json').read_text())
files=[W/x for x in ('launch.py','report_spool.py','incremental_grid.py','incremental_grid.template.cpp','incremental_grid.cpp','_incremental_grid.so','build_incremental_grid.py','test_incremental_grid.py','menu_payload.py','test_menu_payload.py','compare_shared_menus.py','QC_20261218_WU17.json','README_WU17.md','GITHUB_COMMIT_WU17.txt')]
files += [R/x for x in ('WU16_FAST_RESTORE_DRIVE.json','WU17_RESTORE_CHAIN.json','wu17_profile.sh','wu17_tail.pstats','wu17_fixture.log','wu17_build.log','wu17_menu_fixture.log','wu17_bench.sh','wu17_finalize.py','wu17_readme.py','wu17_package.py','wu17_restore_evidence.py','run_candidate_wu17.sh')]
if q['approved_grid_only'] or q['approved_combined']:files.append(R/'run_approved_wu17.sh')
for name in q['runs']:
    p=W/name
    files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
    files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json','native_outputs.npz'))
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
# Only duplicate NPZ artifacts whose complete bytes match the canonical file.
# Every original path/hash is kept for exact restoration; no source/tick data dedup assumptions.
canonical=W/'wu17_control'/'native_outputs.npz'
aliases={}
for p in tuple(files):
    if p.name=='native_outputs.npz' and p!=canonical and p.read_bytes()==canonical.read_bytes():
        aliases[str(p)]={'source':str(canonical),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        files.remove(p)
a=R/'WU17_IDENTICAL_OUTPUT_ALIASES.json'
a.write_text(json.dumps(aliases,indent=2)+'\n');files.append(a)
m=R/'WU17_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU17_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as f:
    for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
    assert f.testzip() is None
    for p in files:assert f.read(str(p))==p.read_bytes()
    for dest,a in aliases.items():assert f.read(a['source'])==pathlib.Path(dest).read_bytes()
print(json.dumps(dict(path=str(z.resolve()),bytes=z.stat().st_size,sha256=hashlib.sha256(z.read_bytes()).hexdigest(),files=len(files),identical_npz_aliases=len(aliases))))
