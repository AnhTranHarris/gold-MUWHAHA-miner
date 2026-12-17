"""Recreate only the V11/V12 geometry input projection from original native clocks.
No fitted predictions are reconstructed in the projected V6 Row. It must not
be used for V6 policy inference. All five geometry outputs must match the
protected source SHA-256 receipts before installation.
"""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess, tempfile
W=Path(__file__).resolve().parents[1]
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pins(p):return {Path(n).name:h for h,n in map(str.split,p.read_text().splitlines())}
def run(m,tape,dest):
    tape=Path(tape).resolve();dest=Path(dest).resolve();dest.mkdir(parents=True,exist_ok=True)
    source=pins(W/'original_v12/DEPENDENCIES.sha256');derived=json.loads((W/'v12_chronological_connection_receipt.json').read_text())['derived_feature_hashes']
    assert sha(tape)==source[f'month{m:02}.bin'], 'incorrect raw quote source'
    with tempfile.TemporaryDirectory(prefix='tl-v12-') as td:
        s=Path(td)
        for v,name in ((6,'replay.cpp'),(8,'scan.cpp'),(11,'events.cpp'),(12,'scan.cpp')):
            (s/f'AOVL30_v{v}').mkdir();shutil.copy2(W/f'original_v{v}'/name,s/f'AOVL30_v{v}'/name)
        # The original V2 clock and V5 duplicate removal are reused verbatim.
        clock=next(l for l in (W/'original_v2/scan.cpp').read_text().splitlines() if 'int64_t bucket=-1, lastEvent=' in l)
        code='''#define AOVL8_SCAN_LIBRARY
#include "AOVL30_v8/scan.cpp"
struct Anchor{int32_t f,kind;int64_t id;};
int main(int argc,char**argv){if(argc!=3)return 2;auto q=load<Q>(argv[1]);int n=q.size();vector<Anchor>a;
'''+clock+'''
 sort(a.begin(),a.end(),[](Anchor x,Anchor y){return x.f<y.f||(x.f==y.f&&x.kind<y.kind);});
 ofstream out(argv[2],ios::binary);int last=-1;for(auto u:a){if(u.f==last)continue;last=u.f;Row r{};r.f=u.f;r.dt=q[u.f-1].t;r.t=q[u.f].t;auto g=peak(q,u.f);r.valid=g.valid;r.y[0]=g.y[0];r.y[1]=g.y[1];out.write((char*)&r,sizeof r);}return !out;}
'''
        (s/'project.cpp').write_text(code)
        for name,src in [('project',s/'project.cpp'),('events',s/'AOVL30_v11/events.cpp'),('dc',s/'AOVL30_v12/scan.cpp')]:subprocess.run(['g++','-std=c++17','-O3',str(src),'-o',str(s/name)],check=True)
        n=s/f'n{m}.projection.bin';e=s/f'e{m}';dc=s/f'dc{m}'
        subprocess.run([str(s/'project'),str(tape),str(n)],check=True)
        subprocess.run([str(s/'events'),str(n),str(tape),str(e)],check=True)
        subprocess.run([str(s/'dc'),str(n),str(e)+'.events',str(tape),str(dc)],check=True)
        expected={**{f'e{m}.{k}':source[f'e{m}.{k}'] for k in ('native','events','features')},**{f'dc{m}.{k}':derived[f'dc{m}.{k}'] for k in ('native','event')}}
        checks={k:sha(s/k) for k in expected};assert checks==expected, {k:(checks[k],expected[k]) for k in expected if checks[k]!=expected[k]}
        # Keep projected input distinct from full V6 policy input.
        for k in expected:shutil.copy2(s/k,dest/k)
        shutil.copy2(n,dest/n.name)
        receipt={'month':m,'raw_sha256':sha(tape),'geometry_hashes':checks,'projection_sha256':sha(n),'projection_rows':n.stat().st_size//112,'purpose':'geometry input projection only; no policy predictions','new_fit':False}
        (dest/f'geometry{m}.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt
def authenticated_geometry(m,tape,dest):
    """Authenticate the exact geometry domain and the native anchor identity."""
    dest=Path(dest);tape=Path(tape)
    source=pins(W/'original_v12/DEPENDENCIES.sha256');derived=json.loads((W/'v12_chronological_connection_receipt.json').read_text())['derived_feature_hashes']
    expected={**{f'e{m}.{k}':source[f'e{m}.{k}'] for k in ('native','events','features')},**{f'dc{m}.{k}':derived[f'dc{m}.{k}'] for k in ('native','event')}}
    native=dest/f'n{m}.bin';projected=dest/f'n{m}.projection.bin';proof=dest/f'geometry{m}.json'
    if not all((dest/k).is_file() for k in expected) or not (native.is_file() or (projected.is_file() and proof.is_file())):run(m,tape,dest)
    assert sha(tape)==source[f'month{m:02}.bin']
    assert all(sha(dest/k)==v for k,v in expected.items()), 'foreign geometry cache'
    if native.is_file():
        assert sha(native)==source[f'input{m}.bin'], 'foreign full V6 policy input'
        return native
    cert=json.loads(proof.read_text());assert cert['month']==m and cert['raw_sha256']==sha(tape) and cert['projection_sha256']==sha(projected) and cert['new_fit'] is False and cert['geometry_hashes']==expected
    return projected

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('month',type=int);p.add_argument('tape');p.add_argument('destination');a=p.parse_args();print(json.dumps(run(a.month,a.tape,a.destination)))
