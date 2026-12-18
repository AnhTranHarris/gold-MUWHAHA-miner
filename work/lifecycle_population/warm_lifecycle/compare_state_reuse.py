"""Full protected parity, without re-running any model or copying tick data."""
import json,sys,sqlite3
from pathlib import Path
from itertools import zip_longest
import numpy as np
R,C=map(Path,sys.argv[1:3])
def eq(a,b):
    return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()
def npz(a,b):
    with np.load(a,allow_pickle=False) as x,np.load(b,allow_pickle=False) as y:
        assert set(x.files)==set(y.files),(a,b)
        for k in x.files:assert eq(x[k],y[k]),(a,k)
        return len(x.files)
def verify_db(path):
    r,c=[sqlite3.connect(f'file:{p/path}?mode=ro',uri=True) for p in (R,C)]
    result={}
    for table,cols,order in [('evidence','group_id,key,value','group_id,key'),('lane_packets','digest,value','digest'),('frontiers','ordinal,records','ordinal')]:
        if not r.execute("SELECT 1 FROM sqlite_master WHERE name=?",(table,)).fetchone():continue
        sql=f'SELECT {cols} FROM {table} ORDER BY {order}'
        n=0
        for a,b in zip_longest(r.execute(sql),c.execute(sql)):
            assert a==b,(path,table,n)
            n+=1
        result[table]=n
    for db in (r,c):assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';db.close()
    return result
res={}
assert (R/'trades.csv').read_bytes()==(C/'trades.csv').read_bytes()
res['trades_exact']=True;res['native_arrays_exact']=npz(R/'native_outputs.npz',C/'native_outputs.npz')
for folder,pattern in [('m08_30000_menus','*.npz'),('bounded_export','early_*.npz')]:
    ra,ca=[sorted((p/folder).glob(pattern)) for p in (R,C)]
    assert [p.name for p in ra]==[p.name for p in ca]
    res[folder]={'files':len(ra),'fields':sum(npz(a,b) for a,b in zip(ra,ca))}
res['research_evidence']=verify_db(Path('research_evidence.sqlite'))
res['account_paths']=verify_db(Path('bounded_export/derived.sqlite'))
r,c=[json.loads((p/'receipt.json').read_text()) for p in (R,C)]
assert r['ln']==c['ln'],'lifecycle receipts or bounded menu memory mismatch'
assert r['recipient_batch']==c['recipient_batch'],'recipient transport receipt mismatch'
assert r['surface_coop']==c['surface_coop'] and r['hazard_coop']==c['hazard_coop'],'downstream policy delivery mismatch'
assert r['offers']==c['offers'] and r['entries']==c['entries']
assert r['coverage']==c['coverage'] and r['route_bank']==c['route_bank'],'entry book coverage or route bank mismatch'
res['all_lifecycle_receipts_exact']=True
assert r['stable_hft']==c['stable_hft']
res['canonical_hft_receipts_exact']=True
res['native_menu_memory']=c['ln']['native_menu_memory']
res['optimization_counters']=c['menu_efficiency']
res['benchmarks']={name:{'processing_s':x['elapsed_s'],'processing_qps':x['quotes']/x['elapsed_s'],'offers':x['offers'],'settled_trades':x['entries'],'menus_bytes':sum(p.stat().st_size for p in (folder/'m08_30000_menus').glob('*.npz'))} for name,x,folder in [('control',r,R),('candidate',c,C)]}
res['throughput_delta_pct']=100*(r['elapsed_s']/c['elapsed_s']-1)
print(json.dumps(res,indent=2))
(C/'parity.json').write_text(json.dumps(res,indent=2))
