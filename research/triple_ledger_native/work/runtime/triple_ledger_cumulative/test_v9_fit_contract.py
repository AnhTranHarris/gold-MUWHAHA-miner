"""Bind original R32 distributional training population/target expression without fitting."""
import ast,hashlib,json,subprocess
from pathlib import Path
import numpy as np
from v9_source import OriginalV9
W=Path(__file__).resolve().parent;v9=OriginalV9(W/'original_v9');z=np.load(W/'v9_fixture_capture.npz');a=z['r'];X=z['X'];geo=z['geo'];paths=z['path'];parent=z['parent']
# V8 delayed oracle data from the same original native quote/anchor scan.
DT=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]);r=np.fromfile(W/'original_rows.bin',DT);seen=set();i=[]
for k,v in enumerate(r):
 if v['kind']>0 and int(v['f']) not in seen:i.append(k);seen.add(int(v['f']))
i=np.array(i);subprocess.run([str(W/"v8_scan_original"),str(W/"v9_rows.bin"),str(W/"quotes.bin"),str(W/"v8_expected")],check=True);np.testing.assert_array_equal(r['f'][i],a['f']);d=np.fromfile(W/'v8_expected.stress','i4').reshape(-1,3,3)[i]
# Exact original source assignments, restricted to pre-fit inputs (no solve or sufficient-statistic mutation).
run=next(n for n in ast.parse((W/'original_v9'/'research.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='run');loop=next(n for n in run.body if isinstance(n,ast.For));wanted={'mask','i','Y','L','target','A'};nodes=[n for n in loop.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in wanted]
# There are prior assignments to i inside model loops; these top-level nodes are the exact fit input expressions.
assert {n.targets[0].id for n in nodes}==wanted
jobs=[]
for mode in (0,1):
 basis=v9.r['transform'](X[:,211*mode:211*mode+187].astype('f4'),geo);env=dict(np=np,a=a,d=d,paths=paths,z=basis,rng=np.random.default_rng(901+mode));exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(W/'original_v9'/'research.py'),'exec'),env);target=env['target'];ix=env['i'];A=env['A'];assert target.shape==(len(ix),20) and A.shape==(len(ix),419) and len(ix)>0 and np.isfinite(target).all();assert np.all(a['t'][ix]+32500<a['dt'][-1]);assert np.all(d[ix,:,0]>0) and np.all(a['valid'][ix]>0);jobs.append(dict(schedule=mode,strict_matured_probe_rows=len(ix),features=A.shape[1],target_coordinates=target.size,target_sha256=hashlib.sha256(target.tobytes()).hexdigest(),normal_equations_executed=False,fit_called=False))
receipt=dict(status='ORIGINAL_V9_FIT_INPUT_CONTRACT_VERIFIED',jobs=jobs,source_population='Independent native probes with all three strictly covered delayed paths and original 32.5s embargo at bounded recorded prefix. Original 18000/month sample cap. Not actual fills or complete monthly corpus.',source_sha256=hashlib.sha256((W/'original_v9'/'research.py').read_bytes()).hexdigest());(W/'v9_fit_contract_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
