"""Isolated malformed input and wrong-frontier qualification (no trading authority)."""
import json,os,shutil,struct,subprocess,sys,tempfile
from pathlib import Path
source=Path(sys.argv[1]).resolve();tape=Path(sys.argv[2]).resolve()
worker=Path(__file__).with_name('wu34_native_qc.py').resolve()
r=Path(__file__).resolve().parents[1]/'work/runtime/triple_ledger_cumulative'
check=json.loads((source/'native_reconstruct_receipt.json').read_text())
start,end=[z['frontier'] for z in check[:2]]
with tape.open('rb') as f:f.seek(start*16);suffix=f.read((end-start)*16)
names=[f'wu34_{prefix}_{n}.bin' for prefix in ('native','component') for n in (start,end)]+[f'wu34_context_{start}.bin',f'wu34_frames_{start}.bin',f'wu34_calls_{start}.bin','native_reconstruct_receipt.json']
cases={
 'truncated_start_owner':(f'wu34_native_{start}.bin',lambda b:b[:-1]),
 'wrong_frontier_owner':(f'wu34_native_{start}.bin',lambda b:(source/f'wu34_native_{end}.bin').read_bytes()),
 'reordered_execution_frame':(f'wu34_frames_{start}.bin',lambda b:b[120:240]+b[:120]+b[240:]),
 'truncated_callback_arguments':(f'wu34_calls_{start}.bin',lambda b:b[:-8]),
 'wrong_terminal_owner':(f'wu34_native_{end}.bin',lambda b:(source/f'wu34_native_{start}.bin').read_bytes())
}
results=[]
for case,(name,mutate) in cases.items():
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  for n in names:
   dest=td/n;dest.write_bytes(mutate((source/n).read_bytes())) if n==name else shutil.copyfile(source/n,dest)
  (td/'suffix.bin').write_bytes(suffix)
  env=dict(os.environ,LD_LIBRARY_PATH=str(r)+':'+os.environ.get('LD_LIBRARY_PATH',''))
  p=subprocess.run([sys.executable,str(worker),'--worker',str(td),str(start),str(end),str(td/'suffix.bin'),str(td/'out.bin')],env=env,capture_output=True,text=True)
  line=json.loads(p.stdout.strip().splitlines()[-1]);assert p.returncode==1 and line['return_code']==0,(case,p.returncode,p.stderr)
  results.append(dict(case=case,rejected=True,native_return_code=0,signal=False))
print(json.dumps(results,indent=2))
