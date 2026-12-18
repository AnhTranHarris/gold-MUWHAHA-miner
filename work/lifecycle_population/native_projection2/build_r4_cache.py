"""Materialize the exact approved R4 AST for Numba's machine-code cache."""
from pathlib import Path
import ast,builtins,sys,hashlib,json
D=Path(__file__).resolve().parent
W=D.parent.parent
sys.path.insert(0,str(W/'native_profit_baseline/wu03'))
import r4_memory
captured=[]
def capture(node,*a,**kw):
    captured.append(node)
    return builtins.compile(node,*a,**kw)
r4_memory.compile=capture
try: r4_memory.build()
finally: del r4_memory.compile
assert len(captured)==1
m=captured[0]
assert [n.name for n in m.body]==['digit','keys','memory_last']
for n in m.body:
    assert len(n.decorator_list)==1
    assert ast.dump(n.decorator_list[0])==ast.dump(ast.Name(id='njit',ctx=ast.Load()))
    n.decorator_list[0]=ast.Call(func=ast.Name(id='njit',ctx=ast.Load()),args=[],keywords=[ast.keyword(arg='cache',value=ast.Constant(True))])
s='"""Generated exact R4 transform; machine-code cache only."""\nimport numpy as np\nfrom numba import njit\n'+ast.unparse(m)+'\n'
# Verify round-trip AST (only imports/decorator cache options changed).
assert ast.dump(ast.Module(body=ast.parse(s).body[3:],type_ignores=[]))==ast.dump(m)
(D/'r4_cached.py').write_text(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
pins={str(p.relative_to(W)):sha(p) for p in (Path(r4_memory.__file__),W/'runtime/triple_ledger_cumulative/original_v2/online.py',D/'r4_cached.py')}
(D/'r4_pins.json').write_text(json.dumps(pins,indent=2)+'\n')
