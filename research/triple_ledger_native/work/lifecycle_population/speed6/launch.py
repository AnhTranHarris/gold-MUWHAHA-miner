"""Explicit experimental launcher. Original baseline runners remain untouched.
Pins the parent source and all acceleration flags in the restart contract."""
import hashlib,os,sys
from pathlib import Path
D=Path(__file__).resolve().parent
PINS={'january':'05f1622d447f82f8848e6d0d5e10be7d80e4e8bf','protected_month':'8478d657d7b3ea079ba541f46d1822963d484c08'}
def patch(mode,source):
    digest=hashlib.sha1(b'blob '+str(len(source)).encode()+b'\0'+source).hexdigest()
    if digest!=PINS[mode]:raise RuntimeError('Parent runner source differs; do not apply an unreviewed acceleration')
    s=source.decode()
    def replace(old,new):
        nonlocal s
        if s.count(old)!=1:raise RuntimeError(f'Parent anchor differs: {old}')
        s=s.replace(old,new,1)
    anchor="  install_v10(ns['v10']);install_v17(ns['v17']);install_v18(ns['v18']);install_v5_last(ns)"
    replace(anchor,anchor+"\n  sys.path.insert(0,str(D/'speed6'))\n  from v5_prefix import install as install_v5_prefix\n  install_v5_prefix(ns)")
    replace('scope=restart_scope(', "source_files.extend((D/'speed6'/'launch.py',D/'speed6'/'v5_prefix.py'))\nscope=restart_scope(")
    if mode=='january':
        replace("'TL_BASELINE_WU10')}","'TL_BASELINE_WU10','TL_V5_TAIL_EXPERIMENT','TL_SPEED6_PARITY')}")
    else:
        replace('"TL_HAZARD_EXACT")}','"TL_HAZARD_EXACT","TL_V5_TAIL_EXPERIMENT","TL_SPEED6_PARITY")}')
    return s

def main():
    mode=sys.argv.pop(1)
    runner=D.parent/f'run_coinexx_{mode}.py'
    required='3' if mode=='january' else '4'
    if os.getenv('TL_EXACT_SPEED')!=required:raise RuntimeError(f'Requires parent TL_EXACT_SPEED={required}')
    sys.argv[0]=str(runner);sys.path.insert(0,str(D.parent))
    exec(compile(patch(mode,runner.read_bytes()),str(runner),'exec'),dict(__file__=str(runner),__name__='__main__'))
if __name__=='__main__':main()
