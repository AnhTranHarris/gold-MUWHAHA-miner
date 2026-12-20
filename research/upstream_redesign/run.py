from pathlib import Path
import json,os,sys,runpy
D=Path(__file__).resolve().parent
lineage=D.parent
sys.path.insert(0,str(lineage/'shared_evidence_plane'))
sys.path.insert(0,str(D))
sys.path.insert(0,str(lineage/"historical_independence"))
import evidence_bridge
from frozen_math_bridge import Bridge
old=evidence_bridge.install
bridges=[]
def install(ns):
    b=old(ns);bridges.append(Bridge(ns,os.getenv('TL_UPSTREAM_CHECK')=='1'));return b
evidence_bridge.install=install
try:runpy.run_path(str(lineage/'historical_independence/run.py'),run_name='__main__')
finally:
    for b in bridges:
        print('UPSTREAM_REDESIGN',json.dumps(b.receipt()),flush=True);b.close()
