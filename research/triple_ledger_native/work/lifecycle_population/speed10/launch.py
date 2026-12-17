"""Additive Speed10 candidate. Preserve Speed9 parent; scoped exact native features
and frozen numerical dispatch, with independent parity probes."""
from pathlib import Path
import importlib.util,sys,os,hashlib
D=Path(__file__).resolve().parent
def source_patch(mode,raw):
    parent=D.parent/'speed9'/'launch.py'
    if hashlib.sha256(parent.read_bytes()).hexdigest()!='636b6af76816cb07787ddc3698325ca42f49ea812cd4393e7f568626bc401c0d':raise RuntimeError('Unqualified Speed9 launcher')
    spec=importlib.util.spec_from_file_location('speed9_pinned_launcher',parent);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    s=mod.source_patch(mode,raw)
    def replace(a,b):
        nonlocal s
        if s.count(a)!=1:raise RuntimeError('Speed10 hook '+a)
        s=s.replace(a,b,1)
    replace(' SPEED9_GEOMETRY=install_geometry()',""" SPEED9_GEOMETRY=install_geometry()
 sys.path.insert(0,str(D/'speed10'))
 from factor_exact import install as factor_install
 from dispatch_frozen import install as dispatch_install
 SPEED10_FACTOR=factor_install()
 SPEED10_DISPATCH=dispatch_install()""")
    replace('  install_stages(ns)',"""  install_stages(ns)
  from feature_exact import install as install_features
  install_features(ns)""")
    replace('scope=restart_scope(', """source_files.extend(D/'speed10'/f for f in ('launch.py','geometry.cpp','geometry.so','feature_exact.py','factor_exact.py','dispatch_frozen.py'))
scope=restart_scope(""")
    replace("'TL_SPEED9_GEOMETRY_PARITY')}","'TL_SPEED9_GEOMETRY_PARITY','TL_SPEED10_FEATURE_PARITY','TL_SPEED10_DISPATCH_PARITY','TL_SPEED10_FACTOR_PARITY')}")
    replace(" atomic_json(OUT/'receipt.json',r)", """ from feature_exact import STATS as feature_stats
 atomic_json(OUT/'speed10_stats.json',dict(feature=dict(feature_stats),factor=dict(SPEED10_FACTOR),dispatch=dict(SPEED10_DISPATCH)))
 atomic_json(OUT/'receipt.json',r)""")
    return s
def main():
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('Speed10 January engineering qualification only')
    runner=D.parent/'run_coinexx_january.py';sys.argv[0]=str(runner);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(mode,runner.read_bytes()),str(runner),'exec'),dict(__file__=str(runner),__name__='__main__'))
if __name__=='__main__':main()
