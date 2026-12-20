"""Use complete parent owner harness with a mandatory final native policy binding."""
from pathlib import Path
import os,sys,runpy,json
from finite_bridge import Finite
D=Path(__file__).resolve().parent
lineage=Path(os.environ['TL_EVIDENCE_LINEAGE']).resolve()
stage=Path(os.environ['TL_HISTORICAL_STAGE']).resolve()
binary=stage/'engine_aovl_historical_independence.so'
routes=stage/'finite_routes.so'
if not binary.is_file() or not routes.is_file():raise FileNotFoundError('compile candidate first')
os.environ['TL_EVIDENCE_BINARY']=str(binary)
for key in ('TL_EVENT_UNION_NATIVE','TL_GEOMETRY_CAP','TL_R03_GOVERNOR'):
    if key in os.environ and os.environ[key]!='1':raise RuntimeError(f'{key}=1 required for historical independence candidate')
    os.environ[key]='1'
sys.path.insert(0,str(Path(os.environ['TL_INHERITED_RUNTIME']).resolve()))
sys.path.insert(0,str(lineage/'native_source_graph'))
from bridge_graph import Graph
old=Graph.install
finite=Finite(os.environ['TL_INHERITED_RUNTIME'],routes)
def install(self,ns):
    old(self,ns)
    finite.install(ns)
Graph.install=install
try:runpy.run_path(str(lineage/'shared_evidence_plane/run_candidate.py'),run_name='__main__')
finally:print('FINITE_ROUTE',json.dumps(finite.receipt()),flush=True)
