import numpy as np,pandas as pd,hashlib,json,pathlib
P=pathlib.Path(__file__).resolve().parent.parent; Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);bounds=np.array([pd.Timestamp(f'2026-{m:02}-01').value//1000000 for m in range(1,10)]+[pd.Timestamp('2026-10-01').value//1000000]); pins=json.loads((P/'LN42/results/transient_pins.json').read_text()); receipts={}; n=0
for m in range(1,10): (P/'raw'/f'month{m:02}.bin').write_bytes(b'')
last=-1
for p in sorted((P/'raw').glob('*part*.bin')):
 a=np.memmap(p,Q,'r');assert a[0]['t']>=last;last=int(a[-1]['t']);n+=len(a);idx=np.searchsorted(a['t'],bounds)
 for m in range(1,10):
  if idx[m]>idx[m-1]:
   with open(P/'raw'/f'month{m:02}.bin','ab') as f:a[idx[m-1]:idx[m]].tofile(f)
 del a
for m in range(1,10):
 p=P/'raw'/f'month{m:02}.bin';h=hashlib.file_digest(open(p,'rb'),'sha256').hexdigest();pin=pins[f'/tmp/ln35/month{m:02}.bin'];assert h==pin['sha256'] and p.stat().st_size==pin['bytes'];receipts[str(m)]={'sha256':h,'rows':p.stat().st_size//16};print(m,receipts[str(m)],flush=True)
assert n==71794750;(P/'LN43/source_receipt.json').write_text(json.dumps(receipts,indent=2))
