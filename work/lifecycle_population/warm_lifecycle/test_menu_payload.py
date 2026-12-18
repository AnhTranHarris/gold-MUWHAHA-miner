"""Real report payload fixture; compare all original menu bytes when reopened.
No new dataset, model or quote computation."""
import os,sys,sqlite3,zlib,json,time,tempfile
from pathlib import Path
W=Path(__file__).resolve().parent;sys.path.insert(0,str(W.parent))
from warm_lifecycle.report_spool import EvidenceStore,encode,decode
src=W/'wu17_control/research_evidence.sqlite'
c=sqlite3.connect(f'file:{src}?mode=ro',uri=True)
rows=list(c.execute("SELECT group_id,key,value FROM evidence WHERE group_id LIKE 'menu:%' ORDER BY rowid"));c.close()
assert rows
with tempfile.TemporaryDirectory() as tmp:
    records=[]
    for enabled in (False,True):
        os.environ['TL_MENU_PAYLOAD_REUSE']=str(int(enabled))
        path=Path(tmp)/f'{int(enabled)}.sqlite';s=EvidenceStore(path)
        start=time.perf_counter()
        for i,(g,k,v) in enumerate(rows):
            s.map(g)[decode(k)]=decode(zlib.decompress(v))
            if i%200==199:s.commit(i)
        s.commit(len(rows));r=s.finish();elapsed=time.perf_counter()-start;s.close()
        # Reopen WITHOUT the optimization flag to verify compatibility.
        os.environ['TL_MENU_PAYLOAD_REUSE']='0';s=EvidenceStore(path,create=False)
        for g,k,v in rows:assert zlib.compress(encode(s.map(g)[decode(k)]),1)==v
        assert s.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        s.close();records.append(dict(enabled=enabled,seconds=elapsed,receipt=r,exact_original_rows=len(rows)))
    print(json.dumps(records,indent=2))
