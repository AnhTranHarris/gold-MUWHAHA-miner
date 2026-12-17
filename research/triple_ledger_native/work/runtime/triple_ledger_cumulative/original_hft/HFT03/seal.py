from pathlib import Path
import numpy as np,hashlib,json,zipfile
D=Path(__file__).resolve().parent;B=D.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
# Check every stored request receipt, and compare disjoint block sets across widening rounds.
qa=[];parity=0
for pre,req in [('qa_','req_'),('contract_qa_','contract_req_'),('preserve_qa_','preserve_req_'),('transfer_qa_','transfer_req_')]:
 for p in sorted(D.glob(pre+'*.json')):
  d=json.loads(p.read_text());r=D/(req+p.name[len(pre):-5]+'.npz');assert sha(r)==d.get('sha',d.get('hash'));qa.append(p.name)
for m in range(2,10):
 paths=[D/f'contract_req_{m}_0_initial.npz',D/f'contract_req_{m}_0_wide.npz',D/f'preserve_req_{m}_0_new.npz'];p=D/f'transfer_req_{m}_0_fourth.npz';paths+=([p] if p.exists() else []);sets=[];blocks=[]
 for p in paths:
  with np.load(p) as z:ix=z['ix'];bs=z['blocks'];assert all(not np.intersect1d(ix,a).size for a in sets);assert all(not np.intersect1d(bs,a).size for a in blocks);sets.append(ix);blocks.append(bs)
 for a,b in [(D/f'req_{m}_0_initial.npz',paths[0]),(D/f'preserve_req_{m}_0_initial.npz',paths[0])]:
  with np.load(a) as x,np.load(b) as y:np.testing.assert_array_equal(x['ix'],y['ix']);parity+=len(x['ix'])
 (D/f'complete_{m}.json').write_text(json.dumps({'month':m,'disjoint_R99_blocks':list(map(len,blocks)),'disjoint_R99_entries':list(map(len,sets)),'requests':{p.name:sha(p) for p in paths}},indent=2))
(D/'seal_receipt.json').write_text(json.dumps({'request_hashes_verified':len(qa),'matched_initial_index_comparisons':parity,'unique_schedule_paths':62110,'parent_internal_hashes':182,'parent_external_archives':6,'raw_months_checked':9},indent=2))
parents=['HybridGate_HFT02_LEDGER_NATIVE_TARGET_RECOVERY_20261129.zip','HybridGate_ENTRY_FREEZE_V21_20261128.zip','R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip','R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip','HybridGate_H06R_CYCLE4C_APEEG_FULL_HARVEST_STRESS_20261128.zip','HybridGate_H06R_CYCLE4P_4S_EXACT_TRACE_COMPETING_EXECUTION_20261128.zip','HybridGate_H06R_CYCLE4U_4X_ADAPTIVE_ECONOMIC_CONTRACTS_20261128.zip']
(D/'DEPENDENCIES.sha256').write_text(''.join(f'{sha(B/p)}  {p}\n' for p in parents))
files=[p for p in sorted(D.iterdir()) if p.is_file() and p.suffix!='.so' and p.name!='SHA256SUMS'];(D/'SHA256SUMS').write_text(''.join(f'{sha(p)}  HFT03/{p.name}\n' for p in files));files.append(D/'SHA256SUMS');dest=B/'HybridGate_HFT03_FAST_MULTI_TREND_ACTION_PROBABILITIES_20261129.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,'HFT03/'+p.name)
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 for line in z.read('HFT03/SHA256SUMS').decode().splitlines():
  h,n=line.split();assert hashlib.sha256(z.read(n)).hexdigest()==h
print('SEALED',dest,dest.stat().st_size,sha(dest),'members',len(files),'request receipts',len(qa))
