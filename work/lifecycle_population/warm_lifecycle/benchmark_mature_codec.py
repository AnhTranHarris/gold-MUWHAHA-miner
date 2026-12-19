"""Independent report-only test on actual stored evidence, rowid order.
This is not a reconstruction of the live compression call stream; the actual
candidate receipt separately records live hits. Timings exclude SQLite read,
decompression and correctness checks. Same payloads, alternating pair order.
"""
import sys,time,json,sqlite3,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from warm_lifecycle.mature_codec import Cache,STATS
p=Path(sys.argv[1]);db=sqlite3.connect(f'file:{p}?mode=ro',uri=True)
# No need to open trading models or quotes.
threshold=int(sys.argv[2]) if len(sys.argv)>2 else 65536
cache=Cache(limit=1<<20,entries=2048,max_payload=threshold) if threshold<65536 else Cache();i=0;ref_s=fast_s=0.;payloads=0;raw_bytes=0
for sql in ('SELECT value FROM evidence ORDER BY rowid','SELECT value FROM lane_packets ORDER BY rowid'):
    for (val,) in db.execute(sql):
        if val.startswith((b'R',b'M')):continue
        raw=zlib.decompress(val)
        # Use fixed engineering frontiers, not pretend these are replay commits.
        if i and i%1024==0:cache.advance()
        if i%2:
            t=time.perf_counter();a=zlib.compress(raw,1);ref_s+=time.perf_counter()-t
            t=time.perf_counter();b=cache.compress(raw,1);fast_s+=time.perf_counter()-t
        else:
            t=time.perf_counter();b=cache.compress(raw,1);fast_s+=time.perf_counter()-t
            t=time.perf_counter();a=zlib.compress(raw,1);ref_s+=time.perf_counter()-t
        assert a==b==val,i
        i+=1;raw_bytes+=len(raw)
db.close();cache.clear()
print(json.dumps(dict(payloads_exact=i,raw_bytes=raw_bytes,reference_s=ref_s,candidate_s=fast_s,speedup=ref_s/fast_s,stats=dict(STATS),max_payload=threshold,scope='persisted payload rowid order; artificial 1024-payload frontier; not live call sequence')))
