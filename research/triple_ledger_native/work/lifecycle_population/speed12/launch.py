"""Speed12 additive native graph candidate; preserve pinned Speed10."""
from pathlib import Path
import importlib.util,sys,os,hashlib
D=Path(__file__).resolve().parent
def source_patch(mode,raw):
    parent=D.parent/'speed10'/'launch.py'
    if hashlib.sha256(parent.read_bytes()).hexdigest()!='ddcb6257bd15dad8489b3474d8772fe50e139582068f74ff845b95cd7de114a0':raise RuntimeError('Unqualified Speed10 launcher')
    spec=importlib.util.spec_from_file_location('speed10_pinned_launcher',parent);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    s=mod.source_patch(mode,raw)
    def replace(a,b):
        nonlocal s
        if s.count(a)!=1:raise RuntimeError('Speed12 hook '+a)
        s=s.replace(a,b,1)
    replace('  install_features(ns)',"""  install_features(ns)
  sys.path.insert(0,str(D/'speed12'))
  from graph_exact import install as install_graph
  install_graph(ns)""")
    replace('scope=restart_scope(', """source_files.extend(D/'speed12'/f for f in ('launch.py','graph.cpp','graph.so','graph_exact.py','side_geometry.py'))
scope=restart_scope(""")
    replace("'TL_SPEED10_FACTOR_PARITY')}","'TL_SPEED10_FACTOR_PARITY','TL_SPEED12_GRAPH_PARITY','TL_SPEED12_ALL_PACKETS')}")
    replace(" atomic_json(OUT/'receipt.json',r)", """ from graph_exact import stats as graph_stats
 atomic_json(OUT/'speed12_stats.json',graph_stats())
 atomic_json(OUT/'receipt.json',r)""")
    return s
def main():
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('Speed12 January engineering qualification only')
    runner=D.parent/'run_coinexx_january.py';sys.argv[0]=str(runner);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(mode,runner.read_bytes()),str(runner),'exec'),dict(__file__=str(runner),__name__='__main__'))
if __name__=='__main__':main()
