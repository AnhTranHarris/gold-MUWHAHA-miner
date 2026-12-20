"""Authenticated matching execution families. Quote calendar never selects a filename."""
from pathlib import Path
from dataclasses import dataclass
import hashlib,json,os,io
import numpy as np
from inherited_dual_entry.model_catalog import ModelCatalog,SourceBundle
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
    catalog:ModelCatalog
    session_calendar:Path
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
    manifest=json.loads((HERE/'owner_catalog.json').read_text())
    choices=[b for b in manifest['bundles'] if b['available_ms']<=first]
    if not choices:raise ValueError('no complete causally authorized execution family at frontier')
    b=max(choices,key=lambda x:x['available_ms'])
    # Pin the latest complete eligible family at the start, not an incoming
    # month or a later incomplete family. ModelCatalog validates original
    # research eligibility. Any future handoff requires a complete bank.
    catalog=ModelCatalog([SourceBundle(b['available_ms'],b['source_id'])])
    for tree,pins in ((base,b['lineage_pins']),(root,b['runtime_pins'])):
        for rel,sha in pins.items():
            path=tree/rel
            if not path.is_file() or digest(path)!=sha:raise ValueError('missing or changed execution artifact: '+rel)
    # Broker sessions control lawful operational entry/flattening, not model IDs.
    external=os.environ.get('TL_VERIFIED_SESSION_CALENDAR')
    expected=os.environ.get('TL_VERIFIED_SESSION_SHA256')
    if bool(external)!=bool(expected):raise ValueError('session calendar requires path and SHA256')
    calpath=Path(external).resolve(strict=True) if external else root/b['calendar']
    payload=calpath.read_bytes()
    sha=hashlib.sha256(payload).hexdigest()
    if external and sha!=expected.lower():raise ValueError('session calendar hash mismatch')
    cal=np.loadtxt(io.BytesIO(payload),delimiter=',',skiprows=1,dtype='i8',ndmin=2)
    if not len(cal) or cal.shape[1]!=4 or (np.diff(cal,axis=1)<=0).any() or (cal[1:,0]<cal[:-1,3]).any():raise ValueError('invalid broker session intervals')
    if first<int(cal[0,0]) or last>=int(cal[-1,3]):raise ValueError('missing verified broker session calendar coverage')
    print('EXECUTION_AUTHORIZATION',json.dumps(dict(source_id=b['source_id'],available_ms=b['available_ms'],first=first,last=last,pinned_files=len(b['lineage_pins'])+len(b['runtime_pins']),tape=tape.name,calendar_sha256=sha,selection='latest_complete_family_at_start')),flush=True)
    return Approved(root,base,tape,b,catalog,calpath)
