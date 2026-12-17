"""Source-native research lane bridge. Separate outputs; no original cache rewrite.
Shadow receipts are independent full native runs, never retrospective best exits.
The C++ engine consumes a shadow episode only after both close ordinals mature.
"""
import ctypes as C
import hashlib,json,os
from pathlib import Path
import numpy as np
K=36; F=40; ENTRY_F=16
class Context(C.Structure):
    _fields_=[('x',C.c_float*F),('group',C.c_int),('side',C.c_int)]
class Episode(C.Structure):
    _fields_=[(k,C.c_int) for k in ('i','f','s','group','anchor','end','units','mark','peak','minmark','giveback','net')]+[('time',C.c_int64),('ctx',Context),('request',C.c_int),('request_time',C.c_int64),('research_trigger',C.c_int)]
DT=np.dtype(Episode)

def digest(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bind(lib):
    lib.hg_trail_configure.argtypes=[C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_char_p];lib.hg_trail_configure.restype=C.c_int
    lib.hg_trail_episode_size.restype=C.c_int;lib.hg_trail_stat.argtypes=[C.c_int];lib.hg_trail_stat.restype=C.c_int64;lib.hg_trail_finish.argtypes=[];lib.hg_trail_finish.restype=None
    lib.hg_trail_set_variant.argtypes=[C.c_int,C.c_double];lib.hg_trail_set_variant.restype=None
    assert lib.hg_trail_episode_size()==DT.itemsize
class Lane:
    def __init__(self,lib,mode,context,f,s,identity,destination,shadow_path=None,q=None):
        bind(lib);self.lib=lib;self.mode=mode;self.context=np.ascontiguousarray(context,dtype='f4');self.shadow=None;self.shadow_meta=None;self.dest=Path(destination);self.identity=identity
        assert self.context.shape==(len(f),ENTRY_F) and np.isfinite(self.context).all()
        self.dest.parent.mkdir(parents=True,exist_ok=True)
        if mode>=3:
            src=Path(shadow_path);meta=json.loads(src.with_suffix('.json').read_text());self.shadow_meta=meta
            parent=json.loads((Path(__file__).parent/'parent_F_identity.json').read_text())
            expected=dict(identity);expected.update(parent)
            if (int(os.getenv('HG_TRAIL_VARIANT','3'))>=11 or os.getenv('HG_CAPTURE_COMMITS')=='1') and meta['identity']!=identity:
                h=Path('/mnt/data/R08_H_20261201/nativeH');expected=dict(identity);expected.pop('policy_model_sha256',None);expected['geometry_sha']=hashlib.sha256((h/'cooperative_trail.hpp').read_bytes()+(h/'trajectory_prior.hpp').read_bytes()+(h/'reliability.hpp').read_bytes()).hexdigest();expected['source_sha']=digest(h/'stream_release.cpp')
                # Early G2 training was recorded before H1/H2 source extensions; bind the exact archived parent receipt.
                archived=h/'integrated_lanes'/src.name
                if archived.exists():
                    proof=json.loads(archived.with_suffix('.json').read_text());assert proof==meta and digest(archived)==meta['sha256'];expected['geometry_sha']=proof['identity']['geometry_sha']
                else:
                    d=Path(__file__).parent;assert src.resolve().parent==(d/'integrated_lanes').resolve();expected['geometry_sha']=hashlib.sha256((d/'cooperative_trail.hpp').read_bytes()+(d/'trajectory_prior.hpp').read_bytes()+(d/'reliability.hpp').read_bytes()).hexdigest();expected['source_sha']=digest(d/'stream_release.cpp')
            assert meta['identity'] in (identity,expected) and meta['sha256']==digest(src),'Shadow lane identity/hash mismatch'  
            assert meta['mode'] in (1,2),'Shadow must be independently generated, non-dual lane'
            z=np.fromfile(src,dtype=DT);assert len(z) and ((z['i']>=0)&(z['i']<len(f))&(z['group']>=0)&(z['group']<K)).all()
            assert np.array_equal(z['f'],f[z['i']]) and np.array_equal(z['s'],s[z['i']])
            assert src.stem.endswith('_episodes')
            receipt=src.with_name(src.stem.removesuffix('_episodes')+'.npz')
            report=receipt.with_suffix('.json')
            assert report.exists() and receipt.exists(),'Complete independent account replay required'
            report_meta=json.loads(report.read_text());assert report_meta['integrated_trailing']==meta
            with np.load(receipt,allow_pickle=False) as r:
                assert np.array_equal(r['f'],f) and np.array_equal(r['s'],s)
                o=r['o'][z['i']];assert (o[:,14]>0).all()
                assert np.array_equal(o[:,1],z['end']) and np.array_equal(o[:,16],z['units'])
                assert np.array_equal(o[:,2],z['request']) and np.array_equal(o[:,3],z['request_time'])
                assert np.array_equal(o[:,5],z['units'].astype('i8')*z['net'])
            assert q is not None and ((z['anchor']>=0)&(z['end']<len(q))).all()
            assert np.array_equal(q['t'][z['end']],z['time'])
            ids=z['i'].astype('i8')*K+z['group'];assert len(np.unique(ids))==len(ids)
            assert ((z['end']>z['anchor'])&(z['anchor']>=z['f'])&(z['units']>0)).all()
            self.shadow=np.ascontiguousarray(z[np.argsort(ids,kind='stable')]);assert meta['mode']==(2 if int(os.getenv('HG_TRAIL_VARIANT','3'))==8 else 1),'Corrective comparator must be specified independent lane'
        ok=lib.hg_trail_configure(mode,self.context.ctypes.data,len(f),None if self.shadow is None else self.shadow.ctypes.data,0 if self.shadow is None else len(self.shadow),os.fsencode(self.dest.with_suffix('.tmp')))
        assert ok,'Native trail refused configuration'
    def finish(self):
        self.lib.hg_trail_finish();os.replace(self.dest.with_suffix('.tmp'),self.dest)
        result={'identity':self.identity,'mode':self.mode,'variant':int(os.getenv('HG_TRAIL_VARIANT','3')),'sha256':digest(self.dest),'shadow_sha256':None if self.shadow_meta is None else self.shadow_meta['sha256'],'stats':[int(self.lib.hg_trail_stat(i)) for i in range(24)]}
        t=self.dest.with_suffix('.json.tmp');t.write_text(json.dumps(result,indent=2));os.replace(t,self.dest.with_suffix('.json'));return result
