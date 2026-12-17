"""Verify original V16 executable scan, frozen archive and nine route sources.
No fitting or archived route decisions are fed into inference.
"""
import hashlib, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from r66_r68_connection import digest
W=Path(__file__).resolve().parent; V=W/'original_v16'; D=W.parent/'tl_gram_scratch'; R=W.parent/'tl_range05_scratch/raw'
assert digest(V/'scan.cpp')==dict((p,h) for h,p in (s.split() for s in (V/'SHA256SUMS').read_text().splitlines()))['scan.cpp']
pins=dict((p,h) for h,p in (s.split() for s in (V/'SHA256SUMS').read_text().splitlines()))
quote_pins=dict((Path(p).name,h) for h,p in (s.split() for s in (V/'RAW_QUOTES.sha256').read_text().splitlines()))
rows=[]
with tempfile.TemporaryDirectory() as t:
 t=Path(t);exe=t/'scan';subprocess.run(['g++','-O3','-std=c++17',str(V/'scan.cpp'),'-o',str(exe)],check=True)
 for m in range(1,10):
  q=R/f'month{m:02}.bin';assert digest(q)==quote_pins[q.name];f=D/f'f{m}.bin';x=D/f'x{m}.bin';y=D/f'y{m}.bin';ref=V/f'policy_decisions_1_{m}.npz';assert digest(ref)==pins[ref.name]
  if m>=2:
   h=V/f'policy_heads_1_{m}.npz';assert digest(h)==pins[h.name]
  tmpx=t/'x.bin';tmpy=t/'y.bin';subprocess.run([str(exe),str(q),str(f),str(tmpx),str(tmpy),'0'],check=True);assert digest(tmpx)==digest(x) and digest(tmpy)==digest(y)
  rows.append(dict(month=m,quote_sha256=digest(q),offer_ordinal_sha256=digest(f),feature_sha256=digest(x),label_sha256=digest(y),original_decision_sha256=digest(ref),n=len(np.fromfile(f,'i4'))))
  print('original feature and label byte parity',m,rows[-1]['n'],flush=True)
(W/'v12_archive_route_source_receipt.json').write_text(json.dumps(dict(status='PASS',scanner_source_sha256=digest(V/'scan.cpp'),months=rows,fit_called=False),indent=2)+'\n')
