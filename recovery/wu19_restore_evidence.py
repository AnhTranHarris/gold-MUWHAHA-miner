"""Materialize byte-identical engineering artifacts after verified WU19 extraction."""
import hashlib,json,pathlib,shutil
R=pathlib.Path('recovery');root=pathlib.Path.cwd().resolve()
def local(path):
    p=(root/path).resolve()
    if not p.is_relative_to(root):raise ValueError('outside restore root')
    return p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for dest,a in json.loads((R/'WU19_IDENTICAL_OUTPUT_ALIASES.json').read_text()).items():
    source=local(a['source']);target=local(dest)
    if sha(source)!=a['sha256']:raise ValueError('canonical native output mismatch')
    if target.exists():
        if sha(target)!=a['sha256']:raise ValueError('refusing to overwrite nonidentical output')
        continue
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    if sha(target)!=a['sha256']:raise ValueError('restored native output mismatch')
