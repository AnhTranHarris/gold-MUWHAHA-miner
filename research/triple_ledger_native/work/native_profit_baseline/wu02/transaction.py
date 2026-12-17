"""Crash-consistent acquisition journal. This is evidence checkpointing, not
portable C++/Python heap serialization. Native restart always replays quotes."""
import json,os,shutil,hashlib
from pathlib import Path
from durable import Durable
from shard import atomic_json
def syncdir(p):
 fd=os.open(p,os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
def read(p):return json.loads(p.read_text())
def recover(out):
 out=Path(out);commit=out/'checkpoint.json'
 if not commit.exists():return
 c=read(commit);p=out/'maturity.bin';pending=out/'maturity.bin.pending';n=c['maturity_bytes']
 # Commit points to an immutable byte-prefix of either completed or pending file.
 # A terminated run may leave a new pending file shorter than an old committed file.
 # Validate the exact byte-prefix digest before touching either source.
 for src in (pending,p):
  if not src.exists() or src.stat().st_size<n:continue
  with src.open('rb') as f:
   h=hashlib.sha256();remaining=n
   while remaining:
    b=f.read(min(1<<20,remaining));h.update(b);remaining-=len(b)
  if h.hexdigest()==c['maturity_sha256']:break
 else:raise ValueError('checkpoint maturity prefix unavailable or corrupt')
 temp=out/'maturity.recover'
 with src.open('rb') as f,temp.open('wb') as g:
  remain=n
  while remain:
   b=f.read(min(1<<20,remain));g.write(b);remain-=len(b)
  g.flush();os.fsync(g.fileno())
 os.replace(temp,p)
 # Shard payloads immutable. Only publish the committed subset of the manifest.
 atomic_json(out/'shards.json',c['manifest'])
 atomic_json(out/'progress.json',c['progress'])
 syncdir(out)
class TransactionalDurable(Durable):
 def __init__(self,out,identity):
  out=Path(out)
  recover(out)
  # Bootstrap only a consistent previous WU01 prefix, before opening scratch.
  if not (out/'checkpoint.json').exists() and (out/'progress.json').exists():
   progress=read(out/'progress.json');manifest=read(out/'shards.json');maturity=out/'maturity.bin'
   n=maturity.stat().st_size
   if n!=progress['maturity_records']*56 or sum(s['count'] for s in manifest['shards'])!=progress['offers']:raise ValueError('prior checkpoint not consistent')
   with maturity.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
   atomic_json(out/'checkpoint.json',dict(version=1,manifest=manifest,progress=progress,maturity_bytes=n,maturity_sha256=digest));syncdir(out)
  super().__init__(out,identity)
  self.commit_path=self.out/'checkpoint.json';self.committed_bytes=0;self.hasher=hashlib.sha256()
 def progress(self,j,total):
  self.last=j
  if self.i>=len(self.manifest['shards']):self.flush()
  self.sink.flush();os.fsync(self.sink.fileno())
  if self.i<len(self.manifest['shards']) or self.sink.tell()<self.oldsize:return
  n=self.sink.tell()
  with self.pending.open('rb') as f:
   f.seek(self.committed_bytes);remaining=n-self.committed_bytes
   while remaining:
    b=f.read(min(1<<20,remaining))
    if not b:raise IOError('short maturity journal')
    self.hasher.update(b);remaining-=len(b)
  self.committed_bytes=n
  progress=dict(received=j,required=total,offers=self.count,maturity_records=self.ready_count,all_quotes_received=j==total,complete=False)
  # fsync shard manifest, then atomically commit its exact state and maturity prefix.
  syncdir(self.out)
  atomic_json(self.commit_path,dict(version=1,manifest=self.manifest,progress=progress,maturity_bytes=n,maturity_sha256=self.hasher.hexdigest()))
  syncdir(self.out)
  atomic_json(self.out/'progress.json',progress)
 def close(self):
  # Prevent a graceful interruption from committing unrecorded maturity suffix.
  super().close()
  if self.commit_path.exists():recover(self.out)
