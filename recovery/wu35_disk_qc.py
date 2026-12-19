"""Independent streamed verification of every sealed journal block and checkpoint chain."""
from pathlib import Path
import hashlib,json,struct,sys
run=Path(sys.argv[1])
checks=json.loads((run/'native_journal_receipt.json').read_text());results=[]
for key,width in [('4d',40),('4e',44),('4f',176),('4f_paths',40)]:
 path=run/'h06_journals'/f'{key}.bin'
 sealed=0;digest=bytes(32);total=0
 if path.exists():f=path.open('rb')
 else:f=None
 try:
  for c in checks:
   j=c['journals'][key];target=j['sealed']
   assert sealed<=target and target%256==0 and j['rows']==target+j['resident']
   while sealed<target:
    buf=f.read(width*256);assert len(buf)==width*256
    digest=hashlib.sha256(digest+buf).digest();sealed+=256;total+=len(buf)
   # Snapshot serializes sealed, chain digest, then vector length as LE u64.
   wire=struct.pack('<Q',sealed)+digest+struct.pack('<Q',j['resident'])
   owner=(run/f"wu35_native_{c['frontier']}.bin").read_bytes()
   assert wire in owner,(key,c['frontier'],sealed,digest.hex())
   results.append(dict(journal=key,frontier=c['frontier'],sealed_rows=sealed,resident=j['resident'],bytes=total,sha256_chain=digest.hex(),chain_in_owner=True))
  if f:assert not f.read(1)
 finally:
  if f:f.close()
print(json.dumps(results,indent=2))
