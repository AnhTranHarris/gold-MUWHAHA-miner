"""Disk-backed reader for exact native chronology receipts, not a new source.
Preserves the original history methods and rejects incomplete production months.
"""
import hashlib, json, os, shutil, zipfile, tempfile
from pathlib import Path
from collections.abc import Mapping
import numpy as np
from scipy.linalg import solve
from v9_source import load
from v12_native_chronological import NativeHistory
from v12_source import ROOT,OriginalV12
from r66_r68_connection import QT,digest

class Arrays(Mapping):
 def __init__(self,path,cache):
  path=Path(path);sha=digest(path);self.root=Path(cache)/sha;self.root.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(path) as z:
   self.keys0=tuple(k[:-4] for k in z.namelist() if k.endswith('.npy') and '/' not in k and k!='proof.npy')
   if len(set(self.keys0))!=len(self.keys0):raise ValueError('duplicate native receipt member')
   # Every array is extracted directly from the sealed original receipt. No
   # unverified cached array or reconstructed value can enter the learner.
   for k in self.keys0:
    dest=self.root/(k+'.npy');fd,tmp=tempfile.mkstemp(dir=self.root)
    try:
     with os.fdopen(fd,'wb') as out,z.open(k+'.npy') as f:shutil.copyfileobj(f,out,1024*1024)
     os.replace(tmp,dest)
    finally:
     if os.path.exists(tmp):os.unlink(tmp)
 def __len__(self):return len(self.keys0)
 def __iter__(self):return iter(self.keys0)
 def __getitem__(self,k):
  if k not in self.keys0:raise KeyError(k)
  return np.load(self.root/(k+'.npy'),mmap_mode='r',allow_pickle=False)

class DiskNativeHistory(NativeHistory):
 def __init__(self,paths,raw_dir,cache):
  raw_dir=Path(raw_dir);self.months={};self.math=OriginalV12();self.fit=load(ROOT/'original_v12/research.py',{'fit'},dict(solve=solve))['fit'];self.threshold=load(ROOT/'recover_r66_r68.py',{'r68_threshold'})['r68_threshold']
  for path in paths:
   with np.load(path,allow_pickle=False) as z:meta=json.loads(str(z['proof']))
   m=int(meta['month']);qpath=raw_dir/f'month{m:02}.bin';q=np.memmap(qpath,QT,'r');n=int(meta['quotes']);c=int(meta['cutoff'])
   assert 0<c<n<=len(q) and meta['full_quotes']==len(q) and meta['frontier_ms']==q['t'][c] and meta['complete_month']==(c==len(q)-1)
   assert meta['source_tape_sha256']==digest(qpath) and meta['quote_sha256']==hashlib.sha256(memoryview(q[:n])).hexdigest() and not meta['fit_called'] and not meta['authority_changed']
   assert m not in self.months and (not self.months or m==max(self.months)+1)
   data=Arrays(path,cache);assert np.all(data['src_dt']<=data['src_fill_ms']) and np.all(data['src_ready_ms']>=data['src_fill_ms']+32000) and np.all(data['src_ready_ms']<=meta['frontier_ms']);self.months[m]=(meta,data)
