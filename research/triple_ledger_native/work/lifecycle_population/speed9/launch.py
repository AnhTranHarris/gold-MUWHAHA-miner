"""Additive Speed9: pinned Speed8, native stage routes, exact geometry reuse.
No parent file changes; restart scope fingerprints candidate source and binary.
"""
from pathlib import Path
import importlib.util,hashlib,sys,os,json
D=Path(__file__).resolve().parent
def source_patch(mode,raw):
    parent=D.parent/'speed8'/'launch.py'
    if hashlib.sha256(parent.read_bytes()).hexdigest()!='da1a166d15177bff18d0173a34d3144815c0ec2d2f1b72fca4d7b04834e906ad':raise RuntimeError('Unqualified Speed8 launcher')
    spec=importlib.util.spec_from_file_location('speed8_pinned_launcher',parent);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    s=module.source_patch(mode,raw)
    def replace(a,b):
        nonlocal s
        if s.count(a)!=1:raise RuntimeError('Missing unique Speed9 hook '+a)
        s=s.replace(a,b,1)
    replace(' exact_speed()',""" exact_speed()
 sys.path.insert(0,str(D/'speed9'))
 from geometry_exact import install as install_geometry
 SPEED9_GEOMETRY=install_geometry()""")
    replace('  SPEED8_COMPONENTS=(ga,la,compact)',"""  SPEED8_COMPONENTS=(ga,la,compact)
  from stage_exact import install as install_stages
  install_stages(ns)""")
    replace('scope=restart_scope(', """source_files.extend(D/'speed9'/f for f in ('launch.py','geometry_exact.py','stage_exact.py','stage_routes.cpp','stage_routes.so'))
scope=restart_scope(""")
    replace("'TL_SPEED8_CAPSULE_INTERVAL')}","'TL_SPEED8_CAPSULE_INTERVAL','TL_SPEED9_STAGE_PARITY','TL_SPEED9_GEOMETRY_PARITY')}")
    replace(" atomic_json(OUT/'receipt.json',r)", """ from stage_exact import STATS as stage_stats
 atomic_json(OUT/'speed9_stats.json',dict(stage=dict(stage_stats),geometry=dict(SPEED9_GEOMETRY)))
 atomic_json(OUT/'receipt.json',r)""")
    return s
def main():
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3':raise RuntimeError('Speed9 candidate January qualification only')
    runner=D.parent/f'run_coinexx_{mode}.py';sys.argv[0]=str(runner);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(mode,runner.read_bytes()),str(runner),'exec'),dict(__file__=str(runner),__name__='__main__'))
if __name__=='__main__':main()
