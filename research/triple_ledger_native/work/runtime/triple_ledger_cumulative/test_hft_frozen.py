import pathlib,subprocess,sys,os
w=pathlib.Path(__file__).resolve().parent/'original_hft'
env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
for name in ['native_cache_test.py','native_prefix_test.py']:
 subprocess.check_call([sys.executable,str(w/name),'2','3'],env=env)
