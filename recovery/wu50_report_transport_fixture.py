"""Bounded real recipient evidence fixture, including raw, reference and duplicate paths."""
import os,sys,sqlite3,pathlib,tempfile,time,json
root=pathlib.Path.cwd();sys.path.insert(0,str(root/'work/lifecycle_population'))
from warm_lifecycle.report_spool import EvidenceStore,encode,decode
import numpy as np
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td); stats={};data=[('source:test',encode(i),encode((i,np.arange(75,dtype='f8')*i))) for i in range(5000)]
 for flag in ('0','1'):
  os.environ['TL_WU38_ZSTD']='1';os.environ['TL_WU50_REPORT_TRANSPORT']=flag
  s=EvidenceStore(p/(flag+'.db'));t=time.monotonic()
  for i,(g,k,raw) in enumerate(data):
   assert not s.contains(g,k)
   s.put_encoded(g,k,raw)
   assert s.contains(g,k)
   if i%101==0:
    assert encode(s.map(g)[i])==raw
    s.put_encoded(g,k,raw)
   if i%499==0:s.commit(i)
  s.commit(len(data));stats[flag]={'time':time.monotonic()-t,**s.finish()};s.close()
 with sqlite3.connect(p/'0.db') as a,sqlite3.connect(p/'1.db') as b:
  assert a.execute('SELECT * FROM evidence ORDER BY group_id,key').fetchall()==b.execute('SELECT * FROM evidence ORDER BY group_id,key').fetchall()
  assert a.execute('SELECT * FROM frontiers').fetchall()==b.execute('SELECT * FROM frontiers').fetchall()
  assert b.execute('PRAGMA integrity_check').fetchone()==('ok',)
 print(json.dumps(stats,indent=2))
