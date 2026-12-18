"""Byte-exact range fixtures, independent frozen model folds, report-only bytes."""
import os,sys,tempfile,sqlite3,zlib
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_COOPERATIVE_SCORE_VERIFY']='1';os.environ['TL_V17_SCORE_REUSE']='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L/'speed3'),str(L/'speed10'),str(L)]
import numpy as np
from v15_source import OriginalV15
from v17_source import OriginalV17
from coop_compute.fast import install_v15 as its15
from static_exact import install_v17 as parent17
from feature_exact import install_v17 as geometry17
from warm_lifecycle.state_reuse import install_v15 as cohort,install_v17 as states,exact
from warm_lifecycle.cooperative_score_reuse import native_v15,reference_v15,regime_packet,regime_reference,install_regime,STATS
from warm_lifecycle.report_codec import Codec,BytesLRU,STATS as CSTATS
from warm_lifecycle.report_spool import EvidenceStore
rng=np.random.default_rng(1508)
for i in range(512):
    raw=[rng.normal(size=(1,11)).astype('f4') for _ in range(2)]
    craw=[rng.normal(size=(1,2)).astype('f4') for _ in range(3)]
    if i%4==0:
        for x in raw:x[0,:6]=[-0.,0.,-1e-44,1e-44,1.,-1.];x[0,7:]=[-0.,1.,-.0,1.]
        craw[0][0,:]=[-0.,0.]
    t=[np.tanh(x[:,j])[0] for x in raw for j in (2,9)]
    a,b=native_v15(raw,craw,t);aa,bb=reference_v15(raw,craw,t)
    exact(a,aa,'V15 raw scores');exact(b,bb,'V15 raw costs')
    g=rng.normal(size=(1,4)).astype('f4');ac=rng.normal(size=(1,2)).astype('f4');v=np.clip(rng.normal(size=1).astype('f4'),0,1);d=rng.normal(size=(1,2)).astype('f4')
    if i%4==0:g[0]=[-0.,0.,1e-44,-1e-44];ac[0]=[-0.,0.];v[0]=-0.;d[0]=[-0.,1e-44]
    rt=[.84130026,.80501099][i%2]
    exact(regime_packet(g,ac,v,d,rt),regime_reference(g,ac,v,d,rt),'regime raw')
print('512 V15 raw and 512 regime raw packets passed',flush=True)
def own15(fast):
    os.environ['TL_COOPERATIVE_SCORE_REUSE']=str(int(fast));v=OriginalV15();its15(v);cohort(v,False);return v
def own17(fast):
    v=OriginalV17();parent17(v);geometry17(v);states(v,False)
    if fast:install_regime(v)
    return v
a,b=own15(False),own15(True);c,d=own17(False),own17(True)
for m in range(1,10):
    for k in range(48):
        x=rng.normal(size=72).astype('f4');z=rng.normal(size=84).astype('f4');h=rng.normal(size=84).astype('f4')
        if k%4==0:x[:4]=[0.,-0.,.15,.35];z[:4]=[.15,-.15,1e-44,-1e-44]
        e15=(m,k%4,k%64,k%16,x,z);e17=(m,x,z,h,[k%4])
        exact(a.static(*e15),b.static(*e15),'full V15 frozen packet')
        exact(c.static(*e17),d.static(*e17),'full V17 regime packet')
    print('frozen fold',m,'passed',flush=True)
x=np.stack([x,x[::-1]]);z=np.stack([z,z[::-1]]);h=np.stack([h,h[::-1]])
exact(a.static(8,[0,3],[1,4],[0,1],x,z),b.static(8,[0,3],[1,4],[0,1],x,z),'V15 multirow fallback')
exact(c.static(8,x,z,h,[0,3]),d.static(8,x,z,h,[0,3]),'regime multirow fallback')
assert STATS['v15_schedule_packets']==768 and STATS['regime_side_packets']==2048 and STATS['regime_fallback']==4
print('score verification',dict(STATS),flush=True)
# Codec byte equality, bounded eviction, independently decoded mutable objects,
# transaction-frontier clearing, byte-identical raw SQLite rows.
codec=Codec()
for i in range(4000):
    x=np.arange(137,dtype='i8').tobytes()+int(i%53).to_bytes(4,'little')
    z=codec.compress(x,1);assert z==zlib.compress(x,1) and codec.decompress(z)==x
assert CSTATS['compress_hits']>0 and CSTATS['decompress_hits']>0
for i in range(5000):
    x=rng.integers(0,256,2048,dtype='u1').tobytes();z=codec.compress(x,1)
    assert codec.decompress(z)==x
    assert codec.write.nbytes<=codec.write.limit and len(codec.write.data)<=codec.write.entries
    assert codec.read.nbytes<=codec.read.limit and len(codec.read.data)<=codec.read.entries
assert CSTATS['compress_evictions']>0 and CSTATS['decompress_evictions']>0
codec.clear();assert not codec.write.data and not codec.read.data
with tempfile.TemporaryDirectory() as td:
    results=[]
    for fast in (False,True):
        os.environ['TL_REPORT_CODEC_REUSE']=str(int(fast));s=EvidenceStore(Path(td)/f'{fast}.sqlite')
        t=s.map('a');u=s.map('b')
        for i in range(100):
            rec={'k':i%4,'data':np.arange(21,dtype='f4')}
            t[i]=rec;u[i]=rec
        a0=t[1];a0['k']=999;assert t[1]['k']==1
        s.commit(100)
        if s.codec is not None:assert not s.codec.write.data and not s.codec.read.data
        results.append(list(s.db.execute('SELECT group_id,key,value FROM evidence ORDER BY group_id,key')))
        s.finish();assert s.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';s.close()
    assert results[0]==results[1]
print('codec exact compressed bytes, bounded eviction, fresh decode and durable keys passed',dict(CSTATS),flush=True)
