"""Build the original V16 feature body on a checked non-owning quote view."""
from pathlib import Path
import hashlib,subprocess
W=Path(__file__).resolve().parent
S=W.parents[1]/'runtime/triple_ledger_cumulative/original_v16/scan.cpp'
src=S.read_bytes()
assert hashlib.sha256(src).hexdigest()=='7f5c70ea21d180440d401f3c08ad09ad6d9f8370fa3c6c3551556ae7af606ab5'
text=src.decode();first=text.index('void feature(');last=text.index('Label label(',first)
f=text[first:last]
assert f.count('const vector<Q>&q')==1
f=f.replace('const vector<Q>&q','const QuoteView&q',1)
cpp=text[:text.index('template<class T>')]+'''
// Non-owning, synchronous, const view. Never retains or copies the tape.
struct QuoteView {
 const Q* data;
 const Q* begin() const noexcept {return data;}
 const Q& operator[](int i) const noexcept {return data[i];}
};
static_assert(sizeof(Q)==16 && alignof(Q)==8);
'''+f+'''
extern "C" int tl_4r_project(const Q* q,int n,const int32_t* d,int N,float* out) noexcept {
 if(n<0 || N<0 || (n && !q) || (N && (!d || !out))) return 0;
 for(int i=0;i<N;++i) if(d[i]<0 || d[i]>=n) return 0;
 try {
  const QuoteView v{q};
  for(int i=0;i<N;++i) feature(v,d[i],out+size_t(i)*NF);
  return 1;
 } catch(...) {return 0;}
}
'''
dest=W/'resident_projection.cpp';dest.write_text(cpp)
subprocess.run(['g++','-O3','-std=c++17','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',str(dest),'-o',str(W/'_resident_projection.so')],check=True)
print('Original 140-coordinate feature body retained; read-only zero-copy native projection built.')
