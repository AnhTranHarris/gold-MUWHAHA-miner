from pathlib import Path
import sys,os,importlib.util
D=Path(__file__).resolve().parent
def source_patch(mode,raw):
    p=D.parent/'speed10/launch.py';spec=importlib.util.spec_from_file_location('roll_speed10_parent',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);s=mod.source_patch(mode,raw)
    def rep(a,b):
        nonlocal s
        if s.count(a)!=1:raise RuntimeError('rolling hook '+a[:90]+' count '+str(s.count(a)))
        s=s.replace(a,b,1)
    # Actual runtime binary, no archived trade decisions.
    if s.count('engine_lifecycle_performance.so')!=2:raise RuntimeError('engine hook')
    s=s.replace("D/'engine_lifecycle_performance.so'","D/'rolling120/engine_rolling120.so'")
    rep('  install_features(ns)',"""  install_features(ns)
  sys.path.insert(0,str(D/'rolling120'))
  from runtime_window import install as install_window
  install_window(ns)""")
    # Legacy raw all-month book report exports no longer accessible to runtime.
    # Keep actual complete settlement journal through FLUSH and record native
    # high-water entries; return only current operational rows in the QC tuple.
    rep("a=s.index('  lane_data={};refs={};proof=None')", """patch("  nb=B('dl41_count',[P])(h);a=np.empty((nb,23),'i8');b=np.empty_like(a);assert B('dl41_read',[P,P,I])(h,ptr(a),nb);assert B('ml_read',[P,P,I])(h,ptr(b),nb);np.testing.assert_array_equal(a[:,:13],b[:,:13]);assert np.isin(a[:,0],fills).all()", "  nb=B('dl41_count',[P])(h);nr=B('hg_roll_count',[P])(h);a=np.empty((nr,23),'i8');b=np.empty_like(a);assert B('hg_roll_read',[P,P,P,I])(h,ptr(a),ptr(b),nr);np.testing.assert_array_equal(a[:,:13],b[:,:13]);assert np.isin(a[:,0],fills).all();roll=np.empty(7,'i8');assert B('hg_roll_stats',[P,P])(h,ptr(roll));assert not len(a) or np.all(a[:,1]>=q[n-1]['t']-120000);ROLL_FINAL.extend(roll.tolist())")
a=s.index('  lane_data={};refs={};proof=None')""")
    rep("ns=dict(base.ns,ENGINE=", "ROLL_FINAL=[]\nns=dict(base.ns,ROLL_FINAL=ROLL_FINAL,ENGINE=")
    rep(" atomic_json(OUT/'receipt.json',r)", """ from runtime_window import STATS as window_stats
 r['rolling120']=dict(zip(('total_entries','live_anchors','resident_anchors','max_resident','loss_live_anchors','loss_max_resident','expired_anchors'),ROLL_FINAL))
 r['rolling120']['receiver']=dict(window_stats)
 atomic_json(OUT/'receipt.json',r)""")
    rep('scope=restart_scope(', """source_files.extend(D/'rolling120'/f for f in ('launch.py','patch_window.py','runtime_window.py','engine_rolling120.so'))
scope=restart_scope(""")
    return s
if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('rolling candidate engineering January only')
    p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(mode,p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
