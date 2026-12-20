"""Rebuild the verified source owner with compact once-issued V5 maturity coordinates."""
from pathlib import Path
import argparse,hashlib,shutil,subprocess,sys,tempfile
D=Path(__file__).resolve().parent;L=D.parent
ap=argparse.ArgumentParser();ap.add_argument('runtime',type=Path);ap.add_argument('stage',type=Path);a=ap.parse_args()
r=a.runtime.resolve();s=a.stage.resolve()
if s.exists() or s==r or r in s.parents:raise RuntimeError('fresh private build stage required')
def run(*args):subprocess.run([str(a) for a in args],check=True)
def copy(p,q):
    q.parent.mkdir(parents=True,exist_ok=True)
    if q.is_symlink():q.unlink()
    shutil.copy2(p,q)
def overlay(p,q):
    for f in p.rglob('*'):
        if f.is_file():copy(f,q/f.relative_to(p))
s.mkdir();run('cp','-as',str(r)+'/.' ,s)
with tempfile.TemporaryDirectory(prefix='tl_source_heads_') as td:
    t=Path(td);gen=t/'lineage'
    for name in ('single_execution_owner','rolling_ledger_plane','event_policy_plane','resident_inference','shared_source_plane'):
        for f in (L/name).iterdir():
            if f.is_file() and f.suffix in ('.py','.hpp'):copy(f,gen/name/f.name)
    run(sys.executable,gen/'single_execution_owner/install_owner.py',r,t/'owner')
    overlay(t/'owner',s)
    run(sys.executable,gen/'event_policy_plane/generate.py',s,t/'generated')
    # Reconstitute the generated support headers, followed by the authenticated
    # final parent native overlay (already contains historical independence).
    overlay(t/'generated',s)
    run(sys.executable,L/'shared_evidence_plane/install.py',t/'generated',t/'candidate')
    overlay(t/'candidate',s)
    copy(gen/'event_policy_plane/source_policy.hpp',s/'source_policy.hpp')
    copy(gen/'shared_source_plane/source_quote_view.hpp',s/'source_quote_view.hpp')
    overlay(L/'bounded_memory/native_overlay',s)
    for f in (L.parent/'candidate').glob('*_view.so'):copy(f,s/f.name)
    # Only the final protected header and exact ABI widths change.
    h=s/'aovl_native.hpp';text=h.read_text()
    def replace(old,new):
        global text
        if text.count(old)!=1:raise RuntimeError('compact maturity ABI anchor: '+old)
        text=text.replace(old,new)
    replace('MaturityPacket<3,30,210,12,0,double,int32_t> matureV5;', 'MaturityPacket<3,20,5,12,0,double,int32_t> matureV5;')
    replace('w.data.insert(w.data.end(),p.v5.begin()+342,p.v5.begin()+372);w.seq.insert(w.seq.end(),p.v5.begin()+132,p.v5.begin()+342);',
        'w.data.insert(w.data.end(),p.v5.begin()+391,p.v5.begin()+411);w.seq.push_back(p.local[106]);w.seq.insert(w.seq.end(),p.local.begin()+111,p.local.begin()+115);')
    replace('profiling.time(2);receive_mature_v5(q,d);auto&w=matureV5;', 'profiling.time(2);auto&w=matureV5;')
    replace('w.seq.data()+210*k','w.seq.data()+5*k')
    # Both consumers now see the same compact V5 evidence.
    if text.count('w.data.data()+30*k')!=2:raise RuntimeError('v5 packet stride')
    text=text.replace('w.data.data()+30*k','w.data.data()+20*k')
    h.write_text(text)
    # Document the exact final generated header for review and reproduction.
    copy(h,D/'aovl_native_compact.hpp')
    script=s/'.build_native_retention.sh'
    run('bash',script)
    print('PASS source owner compact teacher build:',s/'engine_aovl_native_retention.so',flush=True)
