"""Compare all logical payload bytes against the initial lossless unnormalized trial."""
from pathlib import Path
import sys,sqlite3
D=Path.cwd()/'work';sys.path[:0]=[str(D/'runtime/triple_ledger_cumulative'),str(D/'hold_wu01'),str(D/'lifecycle_population')]
from warm_lifecycle.report_spool import EvidenceStore,encode
P=D/'lifecycle_population/warm_lifecycle'
ref=sqlite3.connect(f"file:{P/'qc_spooled30k/research_evidence.sqlite'}?mode=ro",uri=True)
out=EvidenceStore(P/'qc_bounded30k/research_evidence.sqlite',create=False)
a=ref.execute('SELECT group_id,key,value FROM evidence ORDER BY group_id,key')
b=out.db.execute('SELECT group_id,key,value FROM evidence ORDER BY group_id,key')
from itertools import zip_longest
n=0
for x,y in zip_longest(a,b):
 assert x is not None and y is not None and x[:2]==y[:2],n
 assert x[2]==encode(out.decode_value(y[2])),(n,x[0])
 n+=1
assert out.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
print(f'{n} logical evidence payloads exact; integrity_check=ok')
out.close();ref.close()
