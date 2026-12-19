import hashlib,json,pathlib,zipfile
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
q=json.loads((W/'QC_20261218_WU19.json').read_text())
files=[W/x for x in ('launch.py','dependency_groups.py','specialist_math.py','dependency_packet.cpp','_dependency_packet.so','dependency_packet.py','test_dependency_packet.py','QC_20261218_WU19.json','README_WU19.md','GITHUB_COMMIT_WU19.txt')]
files += [R/x for x in ('WU19_RESTORE_CHAIN.json','wu19_dependency_fixture.log','wu19_bench.sh','wu19_finalize.py','wu19_readme.py','wu19_package.py','wu19_restore_evidence.py','run_candidate_wu19.sh')]
if any(q['approved'].values()):files.append(R/'run_approved_wu19.sh')
for name in q['runs']:
    p=W/name
    files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
    files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json','native_outputs.npz'))
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
canonical=W/'wu19_control'/'native_outputs.npz';aliases={}
for p in tuple(files):
    if p.name=='native_outputs.npz' and p!=canonical and p.read_bytes()==canonical.read_bytes():
        aliases[str(p)]={'source':str(canonical),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        files.remove(p)
a=R/'WU19_IDENTICAL_OUTPUT_ALIASES.json'
a.write_text(json.dumps(aliases,indent=2)+'\n');files.append(a)
m=R/'WU19_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU19_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as f:
    for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
    assert f.testzip() is None
    for p in files:assert f.read(str(p))==p.read_bytes()
    for dest,a in aliases.items():assert f.read(a['source'])==pathlib.Path(dest).read_bytes()
print(json.dumps(dict(path=str(z.resolve()),bytes=z.stat().st_size,sha256=hashlib.sha256(z.read_bytes()).hexdigest(),files=len(files),identical_npz_aliases=len(aliases))))
