"""Freeze existing coefficients only, no fit, no tape, one authenticated month."""
import sys,numpy as np,hashlib,json,pathlib
root=pathlib.Path(sys.argv[1]);m=int(sys.argv[2]);p=pathlib.Path(f'hft_{m}.bin')
paths=[root/'original_hft/HFT07'/f'model_{m}.npz',root/'original_hft/HFT07'/f'persist_model_{m}.npz',root/'original_hft/HFT09'/f'model_{m}.npz']
keys=[['teacher','2_co','2_ref','2_tab'],['co','tab'],['tc','co1','ac1','t1']]
for src in paths:
 pins={pathlib.Path(n).name:h for h,n in (l.split(maxsplit=1) for l in (src.parent/'SHA256SUMS').read_text().splitlines() if l.strip())}
 assert hashlib.sha256(src.read_bytes()).hexdigest()==pins[src.name],src
with p.open('wb') as f:
 f.write(np.array([0x48465437,m],'<i4').tobytes())
 for src,ks in zip(paths,keys):
  with np.load(src) as z:
   for k in ks:f.write(np.ascontiguousarray(z[k],dtype='<f4').tobytes())
receipt={'month':m,'sources':{str(x.relative_to(root)):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths},'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
p.with_suffix('.json').write_text(json.dumps(receipt,indent=2))
