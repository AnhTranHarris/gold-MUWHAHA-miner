"""Build diagnostic graph variants with per-native-boundary input/output checksums.
No production callback changes, future targets, or training. Use external copied bundle."""
from pathlib import Path
import argparse,re,subprocess,json,hashlib
p=argparse.ArgumentParser();p.add_argument("bundle",type=Path);a=p.parse_args()
d=a.bundle.resolve()/'lineage/native_source_graph';source=(d/'graph.cpp').read_text()
# Each boundary is hashed by event order, exact scalars and full typed arrays.
# Do not hash pointer values or uninitialized structure padding.
spec={
 'graph17': ('m,pop,g,t,r,out','m pop g:72 t:84 r:84','out:1340'),
 'graph17_policy': ('m,d,dt,t,pop,p,x,out','m d dt t pop p:2 x:1340','out:34'),
 'graph17_teach': ('m,d,kind,y,out','m d kind y:3','out:12'),
 'graph18': ('m,d,dt,t,pop,p,g,x,out,pol','m d dt t pop p:2 g:1340 x:96','out:654 pol:46'),
 'graph18_teach': ('d,y','d y:3',''),
 'graph19': ('m,origin,d,k,dt,decision,t,pop,eligible,p,x,out,pol,pri','m origin d k dt decision t pop eligible p:2 x:72','out:854 pol:48 pri:48'),
 'graph20': ('m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px,out,pol,pri','m origin d k dt decision t pop eligible p:2 x:72 reg:84 px:104','out:696 pol:40 pri:40'),
 'graph21': ('m,origin,k,state,eligible,pop,p,r131,du,reg,morph,out,pol,pri','m origin k state eligible pop p:2 r131:2 du:60 reg:84 morph:96','out:593 pol:38 pri:38'),
 'graph21_target': ('y,out','y:24','out:32'),
}
extras=['\n// QC-only checksum receipts; production binary is not instrumented.\n',f'static uint64_t audit_count[{len(spec)}]{{}},audit_hash[{len(spec)}]{{}};\n',r'''
template<class T>static void witness(int i,const T*p,size_t n){
 const unsigned char*b=(const unsigned char*)p;size_t bytes=n*sizeof(T);
 // Two independent per-boundary counters are exposed: event count and ordered
 // checksum. Exact byte comparison excludes no floating-point field.
 uint64_t h=audit_hash[i];
 while(bytes>=8){uint64_t v;memcpy(&v,b,8);h=(h^v)*1099511628211ULL;b+=8;bytes-=8;}
 while(bytes--){h=(h^*b++)*1099511628211ULL;}
 audit_hash[i]=h;
}
extern "C" uint64_t graph_witness(int i,int kind){if(i<0||i>=9)return 0;return kind?audit_hash[i]:audit_count[i];}
''']
def emit(i,tokens):
 return ''.join(f'witness({i},{v.split(":")[0]},{v.split(":")[1]});' if ':' in v else f'witness({i},&{v},1);' for v in tokens.split())
for i,(name,(args,inputs,outputs)) in enumerate(spec.items()):
 pattern=r'extern "C" int '+name+r'\(([^)]*)\)\{'
 m=re.search(pattern,source)
 if not m: raise RuntimeError(name)
 signature=m[1];source=source.replace(m[0],f'static int audit_original_{name}({signature}){{',1)
 # Parent source graph uses the identical ABI. V17 partial teacher originally
 # leaves output unchanged, but the caller initializes it; hash only final.
 outs=emit(i,outputs)
 if name=='graph17_teach':outs='if(kind){'+outs+'}'
 extras.append(f'extern "C" int {name}({signature}){{++audit_count[{i}];{emit(i,inputs)}int ok=audit_original_{name}({args});if(ok){{{outs}}}return ok;}}\n')
q=d/'audit_generated.cpp';q.write_text(source+'\n'+''.join(extras))
try:subprocess.run(['g++','-O3','-ffp-contract=off','-std=c++17','-shared','-fPIC',str(q),str(d/'v18_memory_bounded.cpp'),str(d/'v18_finite.cpp'),'-o',str(d/'source_graph.so')],check=True)
finally:q.unlink()
bridge=d/'bridge_graph.py';s=bridge.read_text();anchor='  if self.errors:raise RuntimeError(self.errors)'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
  self.lib.graph_witness.argtypes=[I,I];self.lib.graph_witness.restype=C.c_uint64
  print('POLICY_WITNESS',[(int(self.lib.graph_witness(i,0)),int(self.lib.graph_witness(i,1))) for i in range(9)],flush=True)''')
bridge.write_text(s)
m=a.bundle/'manifest.json';data=json.loads(m.read_text())
for f in (d/'source_graph.so',bridge):
 data['files'][str(f.relative_to(a.bundle.resolve()))]=hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
m.write_text(json.dumps(data,indent=2)+'\n')
