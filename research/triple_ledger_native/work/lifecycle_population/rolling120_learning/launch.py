from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
 p=D.parent/'rolling120/launch.py'
 spec=importlib.util.spec_from_file_location('rolling120_parent',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 s=mod.source_patch('january',raw)
 def one(a,b):
  nonlocal s
  if s.count(a)!=1:raise ValueError((a,s.count(a)))
  s=s.replace(a,b,1)
 s=s.replace("D/'rolling120/engine_rolling120.so'","D/'rolling120_learning/engine_rolling120_learning.so'")
 one('  install_window(ns)','  install_window(ns)\n  sys.path.insert(0,str(D/\'rolling120_learning\'))\n  from runtime_learning import install as install_learning\n  install_learning(ns)')
 one('ROLL_FINAL=[]','ROLL_FINAL=[];DERIVED_FINAL=[]')
 one('ns=dict(base.ns,ROLL_FINAL=ROLL_FINAL,ENGINE=', 'ns=dict(base.ns,ROLL_FINAL=ROLL_FINAL,DERIVED_FINAL=DERIVED_FINAL,ENGINE=')
 one('ROLL_FINAL.extend(roll.tolist())','ROLL_FINAL.extend(roll.tolist());derived=np.empty(5,\'i8\');assert B(\'hg_roll_derived\',[P,P])(h,ptr(derived));DERIVED_FINAL.extend(derived.tolist())')
 one(" r['rolling120']['receiver']=dict(window_stats)"," r['rolling120']['receiver']=dict(window_stats)\n from runtime_learning import receipt as learning_receipt\n r['rolling120_learning']=learning_receipt()\n r['fit_called']=bool(r['rolling120_learning']['heads']);r['route_bank']['no_new_fit']=not r['fit_called']\n r['rolling120_learning']['native_derived_resident']=dict(zip(('specialist_contexts','reciprocal_contexts','route_contexts','advanced_source_contexts','aovl_book_records'),DERIVED_FINAL))")
 one('scope=restart_scope(','source_files.extend(D/\'rolling120_learning\'/f for f in (\'launch.py\',\'runtime_learning.py\',\'adaptive.py\',\'direct_teacher.cpp\',\'direct_teacher.so\',\'patch_derived.py\',\'engine_rolling120_learning.so\'))\nscope=restart_scope(')
 return s
if __name__=='__main__':
 mode=sys.argv.pop(1)
 if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
 p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
 exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
