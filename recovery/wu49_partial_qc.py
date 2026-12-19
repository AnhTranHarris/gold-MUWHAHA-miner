"""Compare full native, account and research evidence, not just trade counts."""
import sys,json,sqlite3,itertools,zlib,hashlib,pathlib,time
import numpy as np,zstandard
from pathlib import Path
d=Path("work/lifecycle_population/warm_lifecycle")
a,b=(d/x for x in sys.argv[1:3])
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
x=np.load(a/'native_outputs.npz');y=np.load(b/'native_outputs.npz')
assert x.files==y.files
for k in x.files:
    assert x[k].dtype==y[k].dtype and x[k].shape==y[k].shape and x[k].tobytes()==y[k].tobytes(),k
assert digest(a/'trades.csv')==digest(b/'trades.csv')
ja=json.loads((a/'receipt.json').read_text());jb={'elapsed_s':None}
# Candidate native arrays and reports were emitted; final receipt was blocked by a diagnostic call.
for name in ('matured_research_receipt.json','observer_verification_receipt.json'):
    assert json.loads((a/name).read_text())==json.loads((b/name).read_text()),name
for f in (a/'h06_journals').glob('*.bin'):
    assert digest(f)==digest(b/'h06_journals'/f.name),f.name
z=zstandard.ZstdDecompressor()
def decode(v):
    if v.startswith(b'Z'):return z.decompress(v[1:])
    if v.startswith(b'x'):return zlib.decompress(v)
    return v
def connection(p):
    return sqlite3.connect(f'file:{p}?mode=ro',uri=True)
def compare_sql(file,table,order,compressed=False):
    q=f'SELECT * FROM {table} ORDER BY {order}'
    with connection(a/file) as ca,connection(b/file) as cb:
        n=0
        for r,s in itertools.zip_longest(ca.execute(q),cb.execute(q)):
            assert r is not None and s is not None,(table,n)
            assert (r==s or (compressed and r[:-1]==s[:-1] and decode(r[-1])==decode(s[-1]))),(table,n)
            n+=1
    return n
db='research_evidence.sqlite'
tables={k:compare_sql(db,k,order,c) for k,order,c in [('evidence','group_id,key',True),('lane_packets','digest',True),('frontiers','ordinal',False)]}
for k,order in [('surface','trade,side,event,horizon,lat'),('atlas','trade,side,age,horizon,lat'),('seq','ord'),('paths','trade,side')]:
    tables[k]=compare_sql('wu36_research_reports.sqlite',k,order)
print(json.dumps(dict(exact_native_arrays=len(x.files),trades_exact=True,downstream_research_receipts_exact=True,final_receipt_available=False,journals_exact=True,full_report_rows=tables,control_internal_seconds=ja['elapsed_s'],candidate_internal_seconds=jb['elapsed_s'],control_report_bytes=(a/db).stat().st_size,candidate_report_bytes=(b/db).stat().st_size),indent=2))
