import pathlib,hashlib,json,zipfile
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
files=[W/x for x in ('observer_packet.cpp','_observer_packet.so','observer_packet.py','mature_codec.py','test_observer_packet.py','benchmark_mature_codec.py','launch.py','QC_20261218_WU21.json','README_WU21.md','GITHUB_COMMIT_WU21.txt')]
files+=[R/x for x in ('wu21_bench.sh','wu21_finalize.py','wu21_package.py','WU21_RESTORE_CHAIN.json')]
files+=sorted(R.glob('wu21_*.log'))+sorted(R.glob('wu21_*.time'))+sorted(R.glob('wu21_*fixture.json'))
for name in ('wu21_control','wu21_combined','wu21_packet_only','wu21_control_repeat','wu21_combined_repeat','wu21_codec_only','wu21_verify','wu21_packet_repeat'):
    p=W/name
    if not (p/'receipt.json').exists():continue
    # Complete record-by-record comparison receipts, compact native outputs and
    # trade ledger; never duplicate real quote tapes or massive report SQLite.
    files += [p/x for x in ('receipt.json','trades.csv','native_outputs.npz','progress.json','control.json','restart_scope.json','research_spool_receipt.json','matured_research_receipt.json','parity.json') if (p/x).is_file()]
files=list(dict.fromkeys(files))
assert all(p.is_file() for p in files)
m=R/'WU21_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
p=R/'TL_WARM_LIFECYCLE_WU21_20261218_DELTA.zip'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for f in files:z.write(f,str(f))
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    for f in files:assert hashlib.sha256(z.read(str(f))).digest()==hashlib.sha256(f.read_bytes()).digest()
print(json.dumps(dict(path=str(p.resolve()),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),files=len(files))))
