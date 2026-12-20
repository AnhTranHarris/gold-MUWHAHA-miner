"""Pack frozen lookup tables, NOT labels or scheduled trades."""
import sys, numpy as np, pathlib, json, hashlib
root=pathlib.Path(sys.argv[1])/'original_plerci'; m=int(sys.argv[2]); a=f'{m:02}'; hashes={}
def load(p):
 hashes[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
 return np.load(p)
def emit(f,z): f.write(np.asarray(z,dtype='<f4').tobytes())
with open(f'protection_{m}.bin','wb') as f:
 f.write(b'PLERCI01')
 for role in range(4):
  for side in range(2):
   z=load(root/'plerci'/f'shock_m{a}_r{role}_s{side}_leaf.npz')
   f.write(np.int32(len(z.files)).tobytes())
   for k in range(len(z.files)):
    v=z[str(k)];f.write(np.int32(len(v)).tobytes());emit(f,v)
 z=load(root/'plerci_next'/f'm{a}_leaves.npz')
 for k in range(3):
  keys=[x for x in z.files if x.startswith(f'{k}_')];f.write(np.int32(len(keys)).tobytes())
  for i in range(len(keys)):
   v=z[f'{k}_{i}'];f.write(np.int32(len(v)).tobytes());emit(f,v)
 emit(f,load(root/'plerci_seq'/f'chain_table_{a}.npz')['reserve'])
 z=load(root/'plerci_cliff'/f'model_{a}.npz')
 for key in ('nodes','roots','ends'):
  v=z[key];f.write(np.int32(v.size).tobytes());f.write(v.astype('<f8' if key=='nodes' else '<i4').tobytes())
 import csv
 cc=root/'plerci'/f'shock_cal_{a}.csv'; hashes[str(cc.relative_to(root))]=hashlib.sha256(cc.read_bytes()).hexdigest()
 r=next(csv.DictReader(cc.open()));f.write(np.array([r['loss_weight'],r['gap_buffer']],'<f8').tobytes())
for pat in (f'plerci/shock_m{a}_*.txt',f'plerci_next/m{a}_partition*.txt',f'plerci_seq/m{a}_*.txt',f'plerci_capital/entry_{a}_*.txt'):
 for p in root.glob(pat): hashes[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
pathlib.Path(f'protection_{m}_pins.json').write_text(json.dumps(hashes,indent=2))
