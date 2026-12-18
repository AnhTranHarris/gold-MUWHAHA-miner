"""Complete original replay parity; physical storage normalization is the only
permitted byte difference. Reconstruct all menu records as exact original
typed encoded and compressed bytes. Verify every shared payload digest.
"""
import sys,json,sqlite3,hashlib,zlib
from pathlib import Path
from itertools import zip_longest
P=Path(__file__).resolve()
sys.path.insert(0,str(P.parents[1]))
from warm_lifecycle.report_spool import encode,decode
R,C=map(Path,sys.argv[1:3])
a,b=[json.loads((p/'receipt.json').read_text()) for p in (R,C)]
assert a['month']==b['month'] and a['quotes']==b['quotes']
for key in ('dependency_groups','matured_witness','original_source_callbacks','reference_checks','original_fold_local_initialization','native_specialist_mode','loss_entry_authority','mode','profit_weight','fit_called','retrospective_direction','external_offer_rows_supplied','resident_hold'):
    assert a[key]==b[key],key
def verify_shared_db(path):
    conn,can=[sqlite3.connect(f'file:{p/path}?mode=ro',uri=True) for p in (R,C)]
    result={};referenced=set()
    try:
        for table,cols,order in [('evidence','group_id,key,value','group_id,key'),('lane_packets','digest,value','digest'),('frontiers','ordinal,records','ordinal')]:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE name=?",(table,)).fetchone():continue
            sql=f'SELECT {cols} FROM {table} ORDER BY {order}'
            n=logical=0
            for x,y in zip_longest(conn.execute(sql),can.execute(sql)):
                assert x is not None and y is not None,(path,table,n)
                if x!=y:
                    assert table=='evidence' and x[:2]==y[:2] and x[0].startswith('menu:') and y[2].startswith(b'M'),(path,table,n)
                    digest=y[2][1:33];row=can.execute('SELECT value FROM menu_payloads WHERE digest=?',(digest,)).fetchone()
                    assert row is not None
                    raw=zlib.decompress(row[0]);assert hashlib.sha256(raw).digest()==digest
                    original=zlib.decompress(x[2])
                    rebuilt=encode(decode(zlib.decompress(y[2][33:]))+decode(raw))
                    assert rebuilt==original and zlib.compress(rebuilt,1)==x[2],(path,n,'menu reconstructed bytes')
                    referenced.add(digest);logical+=1
                n+=1
            result[table]=n
            if table=='evidence':result['reconstructed_original_menu_bytes_exact']=logical
        exists=can.execute("SELECT 1 FROM sqlite_master WHERE name='menu_payloads'").fetchone()
        if exists:
            all_digests=set()
            for h,v in can.execute('SELECT digest,value FROM menu_payloads'):
                assert hashlib.sha256(zlib.decompress(v)).digest()==h;all_digests.add(h)
            assert all_digests==referenced
            result['shared_payloads']=len(all_digests)
        else:assert not referenced
        for db in (conn,can):assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        return result
    finally:conn.close();can.close()
source=P.with_name('compare_state_reuse.py').read_text()
assert source.count('m08_30000_menus')==2
source=source.replace('m08_30000_menus',f"m{a['month']:02}_{a['quotes']}_menus")
start=source.index('def verify_db(path):');end=source.index('\nres={}',start)
source=source[:start]+'verify_db=verify_shared_db'+source[end:]
exec(compile(source,str(P.with_name('compare_state_reuse.py')),'exec'))
