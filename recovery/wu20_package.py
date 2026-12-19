import hashlib,json,pathlib,zipfile
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery');P=W/'wu20_mature_profile'
files=[W/x for x in ('mature_profile.py','mature_profile.sh','QC_20261218_WU20.json','README_WU20.md','GITHUB_COMMIT_WU20.txt')]
files += [R/x for x in ('WU20_RESTORE_CHAIN.json','wu20_profile.sh','wu20_finalize.py','wu20_readme.py','wu20_package.py','wu20_mature_profile.log')]
files += [P/x for x in ('mature_windows.json','receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','native_outputs.npz')]
files += sorted(P.glob('wu20_window_*.pstats'))
assert all(p.is_file() for p in files)
m=R/'WU20_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU20_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as f:
    for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
    assert f.testzip() is None
    for p in files:assert hashlib.sha256(f.read(str(p))).digest()==hashlib.sha256(p.read_bytes()).digest()
print(json.dumps(dict(path=str(z.resolve()),bytes=z.stat().st_size,sha256=hashlib.sha256(z.read_bytes()).hexdigest(),files=len(files))))
