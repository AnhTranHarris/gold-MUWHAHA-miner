"""Run combined policy-state and rolling geometry architecture."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
p=here.parent/'resident_inference/run_resident.py'
s=p.read_text().replace('engine_aovl_resident.so','engine_aovl_event_policy.so')
s=s.replace('resident.install(ns);resident.install_evidence(ns)','resident.install(ns);resident.install_evidence(ns)\n from geometry_bridge import install_geometry\n install_geometry(resident,ns)')
s=s.replace('print("RESIDENT",json.dumps(resident.receipt()),flush=True)','print("RESIDENT",json.dumps(resident.receipt()),flush=True)\n if hasattr(resident,"geometry"):print("ROLLING_GEOMETRY",[resident.geometry.rolling_work(i) for i in range(5)],flush=True)\n if hasattr(resident,"union"):print("UNION_WORK",[resident.union.union_work(i) for i in range(2)],flush=True)')
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
