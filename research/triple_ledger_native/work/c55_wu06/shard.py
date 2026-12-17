"""Durable chronological offer and teacher evidence; not an engine-state snapshot.
A restarted process must reproduce the committed prefix before appending.
The full inherited callback sequence remains unchanged.
"""
import hashlib, json, os
from pathlib import Path
import numpy as np
from itertools import product
KEYS=('meta','geometry','clock','route_value','route_valid','publication','pair','calibration','r99','mask','ln_geometry','ln_frozen','r99_parent','r99_pre','r99_branch','r99_original_policy','r99_legacy_mask')
def atomic_json(path,data):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w') as f:
        json.dump(data,f,sort_keys=True); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)
def digest(arrays):
    h=hashlib.sha256()
    for key,a in sorted(arrays.items()):
        a=np.ascontiguousarray(a)
        h.update(key.encode()+b'\0'+str(a.dtype).encode()+b'\0'+str(a.shape).encode()+b'\0')
        h.update(memoryview(a).cast('B'))
    return h.hexdigest()
class Shards:
    def __init__(self,out,identity,limit=128):
        self.out=Path(out); self.out.mkdir(parents=True,exist_ok=True); self.index=self.out/'shards.json';self.limit=limit;self.buf=[];self.i=0;self.count=0
        self.manifest=json.loads(self.index.read_text()) if self.index.exists() else dict(identity=identity,shards=[])
        if self.manifest['identity']!=identity:raise ValueError('source or configuration changed before resume')
    def capture(self,joint,k,d,t,state,original,dual,row,result):
        geo,clock,raw=joint.evidence(k,d)
        p=np.stack([joint.publication(*i) for i in product(range(3),range(3),range(2),range(3))]).reshape(3,3,2,3,4)
        moments=np.stack([joint.peer_moment(*i) for i in product(range(6),range(2),range(2),range(3),range(3))]).reshape(6,2,2,3,3,55)
        cal=np.stack([joint.calibration(*i) for i in product(range(6),range(3),range(2),range(2),range(3),range(3))]).reshape(6,3,2,2,3,3,9)
        assert np.all(p[...,3][p[...,0]>0]<d) and np.all(moments[...,9][moments[...,0]>0]<d) and np.all(cal[...,8][cal[...,0]>0]<d)
        frame=joint.ln_source(); assert frame is not None
        assert k==self.count
        record=(np.array([k,d,t,state,original,dual,result],'i8'),geo,clock,raw['value'],raw['valid'],p,moments,cal,row['x'],row['raw_mask'],frame[1],frame[2],row['p'],row['pre'],row['branch'],row['original_policy_out'],row['mask'])
        self.buf.append(tuple(np.array(a,copy=True) for a in record));self.count+=1
        target=self.manifest['shards'][self.i]['count'] if self.i<len(self.manifest['shards']) else self.limit
        if len(self.buf)>=target:self.flush()
    def flush(self):
        if not self.buf:return
        a={key:np.stack([r[j] for r in self.buf]) for j,key in enumerate(KEYS)};sha=digest(a); name=f'offer_{self.i:06}.npz';path=self.out/name;entry=dict(name=name,sha256_arrays=sha,count=len(self.buf),first_offer=int(a['meta'][0,0]),last_offer=int(a['meta'][-1,0]),last_decision=int(a['meta'][-1,1]))
        if self.i<len(self.manifest['shards']):
            if self.manifest['shards'][self.i]!=entry:raise ValueError('replayed evidence differs at committed shard')
            with np.load(path,allow_pickle=False) as z:
                if digest(dict(z))!=sha:raise ValueError('committed shard corrupt')
        else:
            tmp=path.with_suffix('.tmp')
            with tmp.open('wb') as f:
                np.savez_compressed(f,**a);f.flush();os.fsync(f.fileno())
            os.replace(tmp,path);self.manifest['shards'].append(entry);atomic_json(self.index,self.manifest)
        self.buf.clear();self.i+=1
