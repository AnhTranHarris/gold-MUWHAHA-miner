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
    replace('MaturityPacket<3,30,210,12,0,double,int32_t> matureV5;',
        'struct V5MaturityDelta {size_t cursor=0;int last=-1,frontier=-1;std::vector<int64_t> meta;std::vector<double> data,seq;std::vector<int32_t> label;void clear(){meta.clear();data.clear();seq.clear();label.clear();frontier=-1;}} matureV5;')
    replace('auto&w=matureV5;for(;w.cursor<probes.size();++w.cursor){',
        'auto&w=matureV5;if(w.frontier>=0)throw std::logic_error("unconsumed V5 maturity delta");w.frontier=d;int64_t prev=d>0?q[d-1].t:q[d].t;w.meta.push_back(prev);w.meta.push_back(0);for(;w.cursor<probes.size();++w.cursor){')
    replace('w.ready.push_back(p.v4path.h30);w.due.push_back(q[p.fill].t+32000);w.meta.insert(w.meta.end(),{q[p.decision].t,q[p.fill].t,p.fill});w.data.insert(w.data.end(),p.v5.begin()+342,p.v5.begin()+372);w.seq.insert(w.seq.end(),p.v5.begin()+132,p.v5.begin()+342);w.label.insert(w.label.end(),p.v4path.a30.begin(),p.v4path.a30.end());w.compact();',
        'if(d>0&&p.v4path.h30<=d-1&&q[p.fill].t+32000<=prev)++w.meta[1];w.meta.insert(w.meta.end(),{q[p.decision].t,q[p.fill].t,p.fill});w.data.insert(w.data.end(),p.v5.begin()+391,p.v5.begin()+411);w.seq.push_back(p.local[106]);w.seq.insert(w.seq.end(),p.local.begin()+111,p.local.begin()+115);w.label.insert(w.label.end(),p.v4path.a30.begin(),p.v4path.a30.end());')
    replace('profiling.time(2);receive_mature_v5(q,d);auto&w=matureV5;int n=w.visible(d,q[d].t),k=w.offset(n);',
        'profiling.time(2);auto&w=matureV5;if(w.frontier!=d)throw std::logic_error("V5 delta frontier");int n=(w.meta.size()-2)/3,k=0;')
    replace('throw std::logic_error("resident local evidence");}', 'throw std::logic_error("resident local evidence");w.clear();}')
    replace('receive_mature_v5(q,d);auto&w=matureV5;int n=w.visible(d,q[d].t),k=w.offset(n);',
        'if(!local)throw std::logic_error("V5 cooperative local authority required");receive_mature_v5(q,d);auto&w=matureV5;int n=(w.meta.size()-2)/3,k=0;')
    h.write_text(text)
    # Document the exact final generated header for review and reproduction.
    copy(h,D/'aovl_native_delta.hpp')
    run(sys.executable,L/'v6_v8_finite/patch_owner.py',s)
    script=s/'.build_native_retention.sh'
    run('bash',script)
    print('PASS source owner compact teacher build:',s/'engine_aovl_native_retention.so',flush=True)
