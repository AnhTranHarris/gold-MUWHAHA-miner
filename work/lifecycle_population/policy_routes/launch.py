from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
 p=D.parent/'policy_projection/launch.py';sp=importlib.util.spec_from_file_location('projection_parent',p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 s=m.source_patch(raw)
 def one(a,b):
  nonlocal s
  if s.count(a)!=1:raise ValueError((a,s.count(a)))
  s=s.replace(a,b,1)
 one('install_native();v9();v17()', 'from policy_routes import direct as direct_routes\ninstall_native();v9();v17()')
 one('P=C.c_void_p;I=C.c_int','direct_routes.install()\nP=C.c_void_p;I=C.c_int')
 one('scope=restart_scope(', """source_files.extend(D/'policy_routes'/f for f in ('launch.py','direct.py','build.py','native.so'))
scope=restart_scope(""")
 one(" r['fit_called']=", " r['direct_routes']=dict(direct_routes.STATS)\n r['fit_called']=")
 return s
if __name__=='__main__':
 mode=sys.argv.pop(1)
 if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
 p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
 exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
