"""Random contiguous January speed-only window; no modifications to models or policies."""
from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
p=D.parent/'native_source_packets/launch.py'
sp=importlib.util.spec_from_file_location('approved_parent',p);parent=importlib.util.module_from_spec(sp);sp.loader.exec_module(parent)
if sys.argv.pop(1)!='january' or os.getenv('TL_EXACT_SPEED')!='3' or os.getenv('TL_DISPATCH_STAGE')!='deep' or not __debug__:raise RuntimeError('January engineering only')
p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
s=parent.source_patch(p.read_bytes())
def one(a,b):
    global s
    if s.count(a)!=1:raise ValueError((a,s.count(a)))
    s=s.replace(a,b,1)
one('TAPE=Tape();N=args.prefix or len(TAPE);assert 1<N<=len(TAPE)',"""TAPE=Tape()
# The entire original tape is hash-verified by Tape() before selecting the view.
import random
assert args.prefix==30000 and args.months==1 and not args.verify_restart_from
SEED=20261218
FULL_N=len(TAPE)
OFFSET=random.Random(SEED).randint(60000,FULL_N-args.prefix)
selected=TAPE.tapes[0][OFFSET:OFFSET+args.prefix]
WINDOW=dict(random_seed=SEED,zero_based_start=OFFSET,exclusive_end=OFFSET+args.prefix,quotes=len(selected),first_ms=int(selected[0]['t']),last_ms=int(selected[-1]['t']),source_total_quotes=FULL_N,sha256=hashlib.sha256(selected.tobytes()).hexdigest(),cold_start=True)
TAPE.tapes=[selected];TAPE.ends=[len(selected)]
N=args.prefix;assert N==len(TAPE)
atomic_json(OUT/'random_window.json',WINDOW)
print('RANDOM WINDOW',json.dumps(WINDOW),flush=True)""")
one("scope=restart_scope(", "source_files.append(D/'native_v5v7'/'launch.py')\nscope=restart_scope(")
one("atomic_json(OUT/'restart_scope.json',scope)","scope['speed_window']=WINDOW\natomic_json(OUT/'restart_scope.json',scope)")
one(" r['fit_called']=", " r['speed_window']=WINDOW\n r['fit_called']=")

if os.getenv('TL_R4_CODE_CACHE')=='1':
    one('  install_source_packets(ns)', '  from native_projection2.startup_cache import install as install_r4_code\n  install_r4_code()\n  install_source_packets(ns)')
    one(" r['fit_called']=", " from native_projection2.startup_cache import receipt as cache_receipt\n r['r4_code_cache']=cache_receipt()\n r['fit_called']=")
    one('scope=restart_scope(', "source_files.extend(D/'native_projection2'/f for f in ('launch.py','r4_cached.py','r4_pins.json','startup_cache.py','build_r4_cache.py'))\nscope=restart_scope(")
if os.getenv('TL_RECORD_BLOCKS')=='1':
    assert s.count("D/'policy_projection/engine_policy_projection.so'")==2
    s=s.replace("D/'policy_projection/engine_policy_projection.so'","D/'native_projection2/engine_projection2.so'")
    one('scope=restart_scope(', "source_files.extend(D/'native_projection2'/f for f in ('launch.py','record_blocks.hpp','patch_records.py','build_candidate.py'))\nscope=restart_scope(")
if os.getenv('TL_STARTUP_PROFILE')=='1':
    one('def flush(lib,h,end,offers):\n global sent', '''def flush(lib,h,end,offers):
 global sent
 if end==1025:
  _startup_prof.disable()
  _startup_prof.dump_stats(str(OUT/'startup.pstats'))
 ''')
if os.getenv('TL_V5V7_TIMING')=='1':
    one('def flush(lib,h,end,offers):\n global sent', '''def flush(lib,h,end,offers):
 global sent,_bench_first
 if end==1025:
  _bench_first=(time.monotonic(),time.process_time())
 elif end==N:
  now=(time.monotonic(),time.process_time())
  atomic_json(OUT/'timing.json',dict(quotes=N-1025,wall_s=now[0]-_bench_first[0],cpu_s=now[1]-_bench_first[1]))
 ''')
if os.getenv('TL_V5V7_PROFILE')=='1':
    one('def flush(lib,h,end,offers):\n global sent', '''def flush(lib,h,end,offers):
 global sent,_ipprof,_pyprof
 if end==1025:
  _ipprof=C.CDLL(str(D/'native_hotpath/ip_sample.so'))
  assert _ipprof.tl_profile_start()==1
  import cProfile
  _pyprof=cProfile.Profile();_pyprof.enable()
 elif end==N and '_ipprof' in globals():
  _pyprof.disable();_pyprof.dump_stats(str(OUT/'python_profile.pstats'))
  _ipprof.tl_profile_stop.argtypes=[C.c_char_p]
  assert _ipprof.tl_profile_stop(os.fsencode(OUT/'native_samples.txt'))>0
 ''')
if os.getenv('TL_V5V7_CANDIDATE')=='1':
    one('  install_source_packets(ns)', '  install_source_packets(ns)\n  from native_v5v7.fast import install as install_v5v7\n  install_v5v7(ns)')
    one(" r['fit_called']=", " from native_v5v7.fast import receipt as v5v7_receipt\n r['native_v5v7']=v5v7_receipt()\n r['fit_called']=")
    one('scope=restart_scope(', "source_files.extend(D/'native_v5v7'/f for f in ('launch.py','fast.py','native.cpp','_native.so','build.py'))\nscope=restart_scope(")

ns=dict(__file__=str(p),__name__='__main__')
if os.getenv('TL_STARTUP_PROFILE')=='1':
    import cProfile
    ns['_startup_prof']=cProfile.Profile();ns['_startup_prof'].enable()
exec(compile(s,str(p),'exec'),ns)
