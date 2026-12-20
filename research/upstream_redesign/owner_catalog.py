"""Authenticated matching execution families. Quote calendar never selects a filename."""
from pathlib import Path
from dataclasses import dataclass
import hashlib,json,os
import numpy as np
from inherited_dual_entry.model_catalog import ModelCatalog
HERE=Path(__file__).resolve().parent
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
@dataclass(frozen=True)
class Approved:
    root:Path
    base:Path
    tape:Path
    bundle:dict
    def path(self,name):return self.base/self.bundle[name]
    def runtime(self,name):return self.root/self.bundle[name]

def authorize(root,base,tape,offset,n):
    root=Path(root);base=Path(base);tape=Path(tape).resolve(strict=True)
    if offset<0 or n<2 or tape.stat().st_size%QT.itemsize or (offset+n)*QT.itemsize>tape.stat().st_size:
        raise ValueError('invalid chronological quote tape slice')
    q=np.memmap(tape,QT,'r',offset=offset*QT.itemsize,shape=(n,))
    first,last=int(q[0]['t']),int(q[-1]['t'])
    for i in range(0,n,65536):
        x=q[max(i-1,0):min(n,i+65536)]['t']
        if (np.diff(x)<0).any():raise ValueError('nonchronological quote tape')
    original=ModelCatalog.approved_archive()
    b0,b1=original.select(first),original.select(last)
    if b0.source_id!=b1.source_id:raise ValueError('source-family transition requires authenticated complete-bank handoff')
    manifest=json.loads((HERE/'owner_catalog.json').read_text())
    choices=[b for b in manifest['bundles'] if b['source_id']==b0.source_id and b['available_ms']<=first]
    if not choices:raise ValueError('no complete causally authorized execution family at frontier')
    b=max(choices,key=lambda x:x['available_ms'])
    if b['available_ms']<b0.available_ms:raise ValueError('execution eligibility precedes source eligibility')
    for tree,pins in ((base,b['lineage_pins']),(root,b['runtime_pins'])):
        for rel,sha in pins.items():
            path=tree/rel
            if not path.is_file() or digest(path)!=sha:raise ValueError('missing or changed execution artifact: '+rel)
    # A real broker calendar remains mandatory for the entire replay.
    cal=np.loadtxt(root/b['calendar'],delimiter=',',skiprows=1,dtype='i8',ndmin=2)
    if first<int(cal[0,0]) or last>=int(cal[-1,3]):raise ValueError('missing verified broker session calendar coverage')
    print('EXECUTION_AUTHORIZATION',json.dumps(dict(source_id=b['source_id'],available_ms=b['available_ms'],first=first,last=last,pinned_files=len(b['lineage_pins'])+len(b['runtime_pins']),tape=tape.name)),flush=True)
    return Approved(root,base,tape,b)
