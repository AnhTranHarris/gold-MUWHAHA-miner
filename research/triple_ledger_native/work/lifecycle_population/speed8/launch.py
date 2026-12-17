"""Explicit Speed8 launcher; pins and extends prior experimental sources."""
from pathlib import Path
import hashlib,importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(mode,raw):
    parent=D.parent/'speed7'/'launch.py'
    pins={'launch.py':'761f938ebdf236e42146e974b7506048f347dfc305b523e999f7f9eab3b1b8a4',
          'maturity_online.py':'a583f79ef5b412d8979fb1cb34abb5c497ea446612e295c2330bf7e96765c4d1',
          'target_cache.py':'f530a947f8358153834dd08f24b7168b5fb4450a411a8f75b49c3e4e687c5f66',
          'changed_rows.cpp':'1004504d3a58838e166761a329c48292f75e392afcbd0d60cf2b4e68fcb325aa'}
    for name,digest in pins.items():
        p=parent.parent/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise RuntimeError(f'Unqualified speed7 source: {p}')
    spec=importlib.util.spec_from_file_location('speed7_pinned_launcher',parent)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    text=module.source_patch(mode,raw)
    def replace(old,new):
        nonlocal text
        if text.count(old)!=1:raise RuntimeError(f'Expected unique speed7 hook: {old}')
        text=text.replace(old,new,1)
    replace('  install_maturity(ns,install_v5_prefix)',"  global SPEED8_COMPONENTS\n  ga,la,_target=install_maturity(ns,install_v5_prefix)\n  sys.path.insert(0,str(D/'speed8'))\n  from local_transport import install as install_local\n  compact=install_local(ns)\n  SPEED8_COMPONENTS=(ga,la,compact)")
    replace('scope=restart_scope(', "source_files.extend(D/'speed8'/f for f in ('launch.py','local_transport.py','capsule.py','resident.py'))\nscope=restart_scope(")
    replace(' control.checkpoint(r)',""" if 'SPEED8_COMPONENTS' in globals():
  from capsule import maybe_capture
  maybe_capture(OUT,end,SPEED8_COMPONENTS)
 control.checkpoint(r)""")
    if mode=='january':replace("'TL_SPEED7_PARITY')}","'TL_SPEED7_PARITY','TL_SPEED8_PARITY','TL_SPEED8_CAPSULE','TL_SPEED8_CAPSULE_INTERVAL')}")
    else:replace('"TL_SPEED7_PARITY")}','"TL_SPEED7_PARITY","TL_SPEED8_PARITY","TL_SPEED8_CAPSULE","TL_SPEED8_CAPSULE_INTERVAL")}')
    return text
def main():
    mode=sys.argv.pop(1);required='3' if mode=='january' else '4'
    if os.getenv('TL_EXACT_SPEED')!=required:raise RuntimeError(f'Requires parent TL_EXACT_SPEED={required}')
    runner=D.parent/f'run_coinexx_{mode}.py'
    sys.argv[0]=str(runner);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(mode,runner.read_bytes()),str(runner),'exec'),dict(__file__=str(runner),__name__='__main__'))
if __name__=='__main__':main()
