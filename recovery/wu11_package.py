import json,hashlib,zipfile,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
chain=json.loads((R/'WU10_RESTORE_CHAIN.json').read_text())
chain['purpose']='Restore WU08 approved runtime and optional WU09/WU10/WU11 research candidates; WU11 delta last. No raw quote duplication or model reconstruction.'
chain['archives'].append(dict(name='TL_WARM_LIFECYCLE_WU10_20261218_DELTA.zip',drive_id='1fPx1Ds3MsPJsrbjvMgKYE0w7HfYhXtO6',extract_to='.',bytes=2557062,sha256='8cb48816cc3bb93dfcec1d3ee29f3194bcaef66cd0fda03752df15d50c725344'))
(R/'WU11_RESTORE_CHAIN.json').write_text(json.dumps(chain,indent=2)+'\n')
files=[W/x for x in ('launch.py','launch_wu10_parent.py','patch_causal_scheduler.py','build_causal_scheduler.py','causal_phase.py','engine_causal_scheduler.so','patch_v5_causal_prefix.py','v5_causal_receipt.cpp','build_causal_prefix.py','engine_causal_prefix.so','README_WU11.md','QC_20261218_WU11.json','GITHUB_COMMIT_WU11.txt')]
files += [R/x for x in ('WU11_RESTORE_CHAIN.json','wu11_finalize.py','wu11_package.py','wu05_run.sh','wu11_build.log','wu11_prefix_build.log')]
for name in json.loads((W/'QC_20261218_WU11.json').read_text())['runs']:
 p=W/name
 files.extend(x for x in (R/(name+'.log'),R/(name+'.time'),R/(name+'_parity.log')) if x.exists())
 files.extend(x for x in p.iterdir() if x.name in ('receipt.json','trades.csv','progress.json','restart_scope.json','control.json','matured_research_receipt.json','research_spool_receipt.json','parity.json'))
 if name in ('wu11_control','wu11_prefix','wu11_prefix_verify'):files.append(p/'native_outputs.npz')
files=list(dict.fromkeys(files));assert all(p.is_file() for p in files)
m=R/'WU11_FILE_SHA256.json';m.write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n');files.append(m)
z=R/'TL_WARM_LIFECYCLE_WU11_20261218_DELTA.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
 for p in files:f.write(p,str(p))
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None
 for p in files:assert f.read(str(p))==p.read_bytes()
print(str(z.resolve()),z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest(),hashlib.md5(z.read_bytes()).hexdigest(),len(files))
