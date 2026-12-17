"""Restore missing original monthly quote files only. Existing hashes are checked, not rewritten."""
from pathlib import Path
import hashlib,subprocess,sys,json,tempfile,numpy as np
D=Path(__file__).resolve().parent;raw=Path('/tmp/hg_entryfix/raw');P=json.loads((D/'clean_v4/quote_pins.json').read_text()); parts=[l.split() for l in (D/'clean_v4/ORIGINAL_LOGGER_FILES.sha256').read_text().splitlines()];sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
months=sorted(set(map(int,sys.argv[1:])));pending=[]
for m in months:
 t=raw/f'month{m:02}.bin';p=P[m-1];
 if t.exists():assert sha(t)==p['sha256'];print('EXISTING',m,flush=True)
 else:pending.append(m)
if not pending:sys.exit(0)
with tempfile.TemporaryDirectory(dir=raw) as tmp:
 t=Path(tmp);subprocess.run(['g++','-O3','-std=c++17',str(D/'parse.cpp'),'-lz','-o',str(t/'parse')],check=True)
 # Original logger parts chronological, exact original parser. Select overlapping parts only.
 need={1:(1,2),2:(2,3),3:(3,4),4:(4,5),5:(5,6),6:(6,7),7:(7,8),8:(8,9),9:(9,10)}
 qtype=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);
 for idx in sorted({i for m in pending for i in need[m]}):
  h,n=parts[idx-1];p=D.parent/n;assert sha(p)==h;subprocess.run([str(t/'parse'),str(p),str(t/'part')],check=True);a=np.memmap(t/'part',qtype,'r')
  for m in pending:
   if idx not in need[m]:continue
   start,end=np.array([f'2026-{m:02}-01',f'2026-{m+1:02}-01'],dtype='datetime64[ms]').astype('i8');lo,hi=np.searchsorted(a['t'],[start,end]);
   with (t/f'm{m:02}').open('ab') as fh:a[lo:hi].tofile(fh)
   print('PART',idx,m,lo,hi,flush=True)
  del a;(t/'part').unlink()
 for m in pending:
  f=t/f'm{m:02}';p=P[m-1];assert f.stat().st_size==p['quotes']*16 and sha(f)==p['sha256'],(m,f.stat().st_size,sha(f));f.replace(raw/f'month{m:02}.bin');print('RESTORED',m,p,flush=True)
