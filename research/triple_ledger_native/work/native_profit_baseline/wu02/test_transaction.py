from pathlib import Path
import tempfile,shutil,json,sys,hashlib
D=Path(__file__).resolve().parent;sys.path[:0]=[str(D.parent),str(D.parent.parent/'c55_wu06'),str(D.parent.parent/'runtime/triple_ledger_cumulative')]
from transaction import TransactionalDurable,recover
src=D.parent/'m09_24000_profit-baseline_4.0_fast'/'received'
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'received';shutil.copytree(src,p);m=json.loads((p/'shards.json').read_text());base=(p/'maturity.bin').read_bytes();progress=(p/'progress.json').read_bytes()
 t=TransactionalDurable(p,m['identity']);t.sink.write(base[:56]);t.sink.flush();t.sink.close();t.old.close()
 # Simulated interrupted replay: shorter scratch + uncommitted manifest/progress.
 (p/'shards.json').write_text(json.dumps(dict(m,shards=m['shards']+[dict(count=99)])));(p/'progress.json').write_text('{}')
 recover(p);assert (p/'maturity.bin').read_bytes()==base;assert json.loads((p/'progress.json').read_text())==json.loads(progress);assert json.loads((p/'shards.json').read_text())==m
 # Simulated interrupted extension: longer pending prefix with uncommitted bytes.
 (p/'maturity.bin.pending').write_bytes(base+b'not committed');recover(p);assert (p/'maturity.bin').read_bytes()==base
 print('PASS: interrupted prefix replay and interrupted extension both restore exact previously committed evidence')
