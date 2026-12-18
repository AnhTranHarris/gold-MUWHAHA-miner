"""Validate report-cache key typing and durable byte-for-byte equivalence."""
import sys,tempfile,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from warm_lifecycle.report_spool import EvidenceStore
from warm_lifecycle.menu_efficiency import install_report_cache
import numpy as np
keys=[0,1,True,False,np.int64(1),np.int32(2),('x',1),(True,2),(1,2),(-1,2),((1,2),0),3.0,None]
with tempfile.TemporaryDirectory() as d:
    def run(path):
        store=EvidenceStore(path)
        for epoch in range(5):
            for k,key in enumerate(keys):
                # use independent groups because True and integer 1 differ
                # by serialized type, np.int64(1) and 1 are equivalent.
                group=store.map(f'key:{k}');group[key]=np.arange(k+1,dtype='i4')
                assert key in group and np.array_equal(group[key],np.arange(k+1,dtype='i4'))
            for i in range(3000):
                group=store.map(f'synthetic:{i%3}');group[(i,i+1)]=i
                assert (i,i+1) in group
            store.commit(epoch)
        store.finish();store.close()
        db=sqlite3.connect(path);res=list(db.execute('SELECT group_id,key,value FROM evidence ORDER BY group_id,key'));db.close();return res
    original=run(Path(d)/'before.sqlite')
    cache=install_report_cache()
    candidate=run(Path(d)/'after.sqlite')
    assert original==candidate and cache.cache_info().currsize<=8192
    print(len(candidate),'exact typed records',cache.cache_info())
