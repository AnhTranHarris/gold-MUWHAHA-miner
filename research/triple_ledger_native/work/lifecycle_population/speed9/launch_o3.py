"""Optional native O3 experiment; retains all Speed9 and Speed8 source computations."""
from pathlib import Path
import sys,os
from launch import source_patch
D=Path(__file__).resolve().parent
mode=sys.argv.pop(1)
if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3':raise RuntimeError('January qualification only')
p=D.parent/'run_coinexx_january.py'
s=source_patch(mode,p.read_bytes())
assert s.count('engine_lifecycle_performance.so')==2
s=s.replace('engine_lifecycle_performance.so','engine_lifecycle_speed9_o3.so')
s=s.replace("scope=restart_scope(", "source_files.extend(D/'speed9'/f for f in ('launch_o3.py','build_o3.py'))\nscope=restart_scope(",1)
sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
exec(compile(s,str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
