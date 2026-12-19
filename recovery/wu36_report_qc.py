"""Independently compare streamed report storage to every immutable native disk row."""
import json,sqlite3,sys
from pathlib import Path
import numpy as np
p=Path(sys.argv[1])
last=json.loads((p/'native_journal_receipt.json').read_text())[-1]['journals']
r=json.loads((p/'wu36_report_range_receipt.json').read_text())
results={}
dbpath=p/'wu36_research_reports.sqlite'
with sqlite3.connect(f'file:{dbpath.resolve()}?mode=ro',uri=True) as db:
 assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
 for name,width,table in [('4d',10,'surface'),('4e',11,'atlas'),('4f',44,'seq'),('4f_paths',10,'paths')]:
  n=db.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
  assert n==last[name]['rows']==r['by_kind'][name]
  path=p/'h06_journals'/f'{name}.bin'
  got=0
  if path.exists():
   with path.open('rb') as f:
    while (a:=np.fromfile(f,dtype='<i4',count=width*256)).size:
     assert a.size==width*256
     for row in a.reshape(-1,width):
      v=tuple(map(int,row))
      if name=='4d':
       out=db.execute('SELECT trigger,settle,delta,minimum,maximum FROM surface WHERE trade=? AND side=? AND event=? AND horizon=? AND lat=?',v[:5]).fetchone()
       assert out==v[5:]
      elif name=='4e':
       key=v[:2]+v[3:6];out=db.execute('SELECT im,tr,la,v0,v1 FROM atlas WHERE trade=? AND side=? AND age=? AND horizon=? AND lat=?',key).fetchone()
       assert out==v[6:]
      elif name=='4f':
       out=db.execute('SELECT raw FROM seq WHERE ord=?',(got,)).fetchone();assert out[0]==row.tobytes()
      else:
       out=db.execute('SELECT raw FROM paths WHERE trade=? AND side=?',(v[0],v[2])).fetchone();assert out[0]==row.tobytes()
      got+=1
  assert got==last[name]['sealed']
  results[name]=dict(all_rows=n,independently_compared_sealed=got,resident_tail=last[name]['resident'])
out=dict(results=results,integrity=True,all_rows=sum(x['all_rows'] for x in results.values()),independently_compared_sealed=sum(x['independently_compared_sealed'] for x in results.values()),sqlite_main_file_bytes_after_close=dbpath.stat().st_size,largest_raw_transfer_bytes=r['peak_raw_bytes'],raw_transfer_block_limit=r['maximum_native_chunk_rows'],whole_report_native_array_allocations=r['whole_report_array_allocations'])
print(json.dumps(out))
