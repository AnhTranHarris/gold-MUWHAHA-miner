"""Opt-in speed7 extends speed6 without modifying its launcher or baseline."""
from pathlib import Path
import hashlib, importlib.util, sys, os
D=Path(__file__).resolve().parent
def source_patch(mode,raw):
    parent=D.parent/'speed6'/'launch.py'
    pins={parent:'effb81b2340a5b2ab3c0ffad5368127fab182a5e20812331ca1cd84e52cbc0cb',
          parent.with_name('v5_prefix.py'):'4744d988ffba73ff741ba98c2442025a839a03877a67b41e3049db109791f58c'}
    for path,digest in pins.items():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise RuntimeError(f'Unqualified speed6 parent: {path}')
    spec=importlib.util.spec_from_file_location('speed6_pinned_launcher',parent)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    text=module.patch(mode,raw)
    def replace(old,new):
        nonlocal text
        if text.count(old)!=1:raise RuntimeError(f'Expected unique speed6 hook: {old}')
        text=text.replace(old,new,1)
    replace('  install_v5_prefix(ns)',"  sys.path.insert(0,str(D/'speed7'))\n  from maturity_online import install as install_maturity\n  install_maturity(ns,install_v5_prefix)")
    replace('scope=restart_scope(', "source_files.extend(D/'speed7'/f for f in ('launch.py','maturity_online.py','target_cache.py','changed_rows.cpp','changed_rows.so'))\nscope=restart_scope(")
    if mode=='january':
        replace("'TL_SPEED6_PARITY')}","'TL_SPEED6_PARITY','TL_SPEED7_PARITY')}")
    else:
        replace('"TL_SPEED6_PARITY")}','"TL_SPEED6_PARITY","TL_SPEED7_PARITY")}')
    return text
def main():
    mode=sys.argv.pop(1);required='3' if mode=='january' else '4'
    if os.getenv('TL_EXACT_SPEED')!=required:raise RuntimeError(f'Requires parent TL_EXACT_SPEED={required}')
    runner=D.parent/f'run_coinexx_{mode}.py'
    sys.argv[0]=str(runner);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(mode,runner.read_bytes()),str(runner),'exec'),dict(__file__=str(runner),__name__='__main__'))
if __name__=='__main__':main()
