"""Warm-only call profile of unchanged Speed9 engine; not a throughput benchmark."""
from pathlib import Path
import sys,os,cProfile
D=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(D/'speed9'))
from launch import source_patch
p=D/'run_coinexx_january.py';s=source_patch('january',p.read_bytes())
assert s.count(' control.checkpoint(r)')==1
s=s.replace(' control.checkpoint(r)'," control.checkpoint(r)\n if end==1025:PROFILE.enable()",1)
scope=dict(__file__=str(p),__name__='__main__',PROFILE=cProfile.Profile())
s=s.replace(" atomic_json(OUT/'receipt.json',r)"," PROFILE.disable();PROFILE.dump_stats(str(OUT/'warm.prof'))\n atomic_json(OUT/'receipt.json',r)",1)
sys.argv[0]=str(p);sys.path.insert(0,str(D));exec(compile(s,str(p),'exec'),scope)
