"""Verified first-landmark matching of two separately executed native account policies."""
import ctypes as C, json, os
from pathlib import Path
import numpy as np
from native_trail_bridge import DT, digest
PAIR=np.dtype([('base',DT),('active',DT)])
PARENT=Path('/mnt/data/R08_H_20261201/nativeH')
def first_episode(z):
 z=z[np.lexsort((z['anchor'],z['i']))];return z[np.r_[True,z['i'][1:]!=z['i'][:-1]]] if len(z) else z
def verified(path,q,f=None,s=None,identity=None,all_visits=False):
 path=Path(path);m=json.loads(path.with_suffix('.json').read_text());assert m['sha256']==digest(path)
 receipt=path.with_name(path.stem.removesuffix('_episodes')+'.npz');report=json.loads(receipt.with_suffix('.json').read_text());assert report['integrated_trailing']==m and m['identity']['direction']=='original_R99'
 z=np.fromfile(path,DT)
 with np.load(receipt) as r:
  if f is not None:assert np.array_equal(r['f'],f) and np.array_equal(r['s'],s)
  assert ((z['i']>=0)&(z['i']<len(r['f']))).all() and np.array_equal(z['f'],r['f'][z['i']]) and np.array_equal(z['s'],r['s'][z['i']]);o=r['o'][z['i']];assert (o[:,14]>0).all() and np.array_equal(o[:,1],z['end']) and np.array_equal(o[:,5],z['net'].astype('i8')*z['units']) and np.array_equal(o[:,16],z['units'])
 assert ((z['anchor']>=z['f'])&(z['anchor']<z['end'])&(z['end']<len(q))).all() and np.array_equal(q['t'][z['end']],z['time'])
 if identity is not None:
  for k in identity:
   if k not in ('geometry_sha','policy_model_sha256'):assert m['identity'][k]==identity[k],k
 return (z if all_visits else first_episode(z)),m

def matched(base,active,sequential=False):
 bk=base['i'].astype('i8')*36+base['group'] if sequential else base['i'];ak=active['i'].astype('i8')*36+active['group'] if sequential else active['i']
 _,ib,ia=np.intersect1d(bk,ak,assume_unique=True,return_indices=True);b=base[ib];a=active[ia];ok=np.ones(len(b),bool)
 for k in ('f','s','anchor','units','group'):ok&=b[k]==a[k]
 p=np.zeros(ok.sum(),PAIR);p['base']=b[ok];p['active']=a[ok];return p

def uncommitted(z,active_path):
 p=Path(active_path);cp=p.with_name(p.stem.removesuffix('_episodes')+'_commits.bin');report=json.loads(p.with_name(p.stem.removesuffix('_episodes')+'.json').read_text());assert digest(cp)==report['first_commit_sha256'];r=np.fromfile(cp,'i4').reshape(-1,2);m=np.full(int(r[:,0].max())+1,-2,'i4');m[r[:,0]]=r[:,1];assert np.all(m[z['i']]>=-1);return z[(m[z['i']]<0)|(z['anchor']<=m[z['i']])]
def attach(lib,base_path,active_path,q,f,s,identity):
 seq=int(os.getenv('HG_TRAIL_VARIANT','3'))>=14;b,bm=verified(base_path,q,f,s,identity,seq);a,am=verified(active_path,q,f,s,identity,seq)
 if seq:a=uncommitted(a,active_path)
 assert bm['mode']==1 and am['mode']==4 and bm['variant']==am['variant']==7
 p=matched(b,a,seq);assert len(p)>0 and np.all(np.diff(p['base']['i'].astype('i8')*36+p['base']['group'])>0)
 lib.hg_policy_pair_size.restype=C.c_int;assert lib.hg_policy_pair_size()==PAIR.itemsize
 lib.hg_policy_configure.argtypes=[C.c_void_p,C.c_int];lib.hg_policy_configure.restype=C.c_int;assert lib.hg_policy_configure(p.ctypes.data,len(p))==1
 lib.hg_policy_stat.argtypes=[C.c_int];lib.hg_policy_stat.restype=C.c_int64
 return p,{'base_sha256':bm['sha256'],'active_sha256':am['sha256'],'matched':len(p),'pair_sha256':__import__('hashlib').sha256(p.tobytes()).hexdigest()}
