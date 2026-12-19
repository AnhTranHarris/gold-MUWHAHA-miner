"""Qualify each actual Python observer operation against original formulas, and
restart a fresh interpreter on the real checkpoint with only suffix quotes."""
import hashlib,itertools,json,os,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for p in ('work/runtime/triple_ledger_cumulative','work/hold_wu01','work/hold_wu03','work/lifecycle_population'):
    sys.path.insert(0,str(ROOT/p))
from warm_lifecycle.observer_context import Context,QT,feature_hash,tuple_digest
def rows(path):
 with path.open() as f:
  for line in f:yield json.loads(line)
def replay(c,ops):
 counts=Counter()
 for op,f,j,s,want,ai in ops:
  if op=='fill':
   c.capture(f);v=str(c.active[f])
  elif op=='cash':v=str(c.cash(f,j,s))
  elif op=='feature':v=feature_hash(*c.feature(f,j,s))
  elif op=='atlas':v=tuple_digest(c.atlas(f,j,s,ai))
  else:raise ValueError(op)
  assert v==want,(op,f,j,s,want,v)
  counts[op]+=1
 return dict(counts)
def worker(p):
 q=np.fromfile(p/'suffix.bin',QT);m=json.loads((p/'meta.json').read_text());raw=(p/'state.bin').read_bytes()
 c=Context.restore(raw,q,m['frontier'])
 assert c.state()==raw
 counts=replay(c,rows(p/'events.jsonl'))
 c.advance(m['frontier']+len(q)-1)
 print(json.dumps(dict(pid=os.getpid(),suffix_rows=len(q),original_prefix_supplied=False,exact=True,counts=counts,terminal_context_rows=len(c.q))))
def original(q,ops):
 from h06r4n_source import N
 from h06r4e_event_connection import scalar_key
 count=Counter();vol=Counter()
 for op,f,j,s,want,ai in ops:
  if op=='fill':v=str(int(np.searchsorted(q['t'][:f+1],int(q['t'][max(0,f-1)])-30000,'left')))
  elif op=='cash':v=str(int(q['b'][f]-q['a'][j]-2 if s else q['b'][j]-q['a'][f]-2))
  elif op=='feature':
   z,full=N['feature'](q[:j+1],np.array([f],'i4'),np.array([s],'i1'),np.array([-1],'i4'),False)
   v=feature_hash(z,full);vol['old_feature_input_rows']+=j+1
   start=int(np.searchsorted(q['t'][:f+1],int(q['t'][max(0,f-1)])-30000,'left'));vol['new_feature_input_rows']+=j-start+1
  elif op=='atlas':
   v=tuple_digest(scalar_key(q[:j+1],f,s,j,ai));vol['old_atlas_input_rows']+=j+1;vol['new_atlas_input_rows']+=j-f+1
  else:raise ValueError(op)
  assert v==want,(op,f,j,s,ai,want,v)
  count[op]+=1
 return dict(counts=dict(count),quote_input_span=dict(vol),exact=True)
def run(tape,out):
 q=np.memmap(tape,QT,'r');e=out/'wu33_observer_events.jsonl';checks=json.loads((out/'observer_recovery_receipt.json').read_text());proof=original(q,rows(e));children=[]
 for m in checks:
  end=m['frontier'];raw=(out/f'wu33_observer_{end}.bin').read_bytes();assert hashlib.sha256(raw).hexdigest()==m['sha256']
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);q[end:].tofile(p/'suffix.bin');(p/'state.bin').write_bytes(raw);(p/'meta.json').write_text(json.dumps(m))
   with (p/'events.jsonl').open('w') as f:
    for op in itertools.islice(rows(e),m['audit_rows'],None):f.write(json.dumps(op,separators=(',',':'))+'\n')
   child=json.loads(subprocess.check_output([sys.executable,__file__,'worker',str(p)],text=True))
   children.append(dict(frontier=end,**child))
 return dict(quotes=len(q),original=proof,fresh_process=children,qualification_only=True)
if __name__=='__main__':
 if sys.argv[1]=='worker':worker(Path(sys.argv[2]))
 else:print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
