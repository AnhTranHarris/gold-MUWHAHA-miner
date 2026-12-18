"""Original HFT01 causal state reconstruction, emit only the requested tail."""
from pathlib import Path
import hashlib,subprocess,re
D=Path(__file__).resolve().parent
P=D.parent.parent/'runtime/triple_ledger_cumulative/original_hft/HFT01/native.cpp'
s=P.read_text()
start=s.index('extern "C" void extract(');end=s.index('// Causal replay',start)
body=s[start:end]
# Retain the original complete state transitions, all lookback and the 96 columns.
# Earlier feature packing and label work have no side effects on that state.
p=body.index(' for(int i=0;i<N;i++){')
q=body.index(' if(!labels)continue;')
fn=body[p:q]
fn=fn.replace(' for(int i=0;i<N;i++){',' {int i=0;',1)
needle='int64_t row=off[i]+j-a-1;float*x=X+row*D;O[row]=j-a;'
assert fn.count(needle)==1
fn=fn.replace(needle,'if(j!=last)continue;float*x=X;*O=j-a;',1)
needle='const int nn=last-st+1;'
assert fn.count(needle)==1
fn=fn.replace(needle,'if(last!=n-1||last<=a)return 0;const int nn=last-st+1;',1)
out=s[:start]+'extern "C" int tl_hft01_tail(const Q*q,int n,const int*f,const int8_t*s,float*X,int*O){\n if(!q||!f||!s||!X||!O||*f<0||*f>=n-1||(*s!=0&&*s!=1))return 0;\n'+fn+'\n }\n }\n return 1;\n}\n'
(D/'hft_tail.cpp').write_text(out)
subprocess.run(['g++','-O2','-fno-fast-math','-ffp-contract=off','-std=c++17','-shared','-fPIC',str(D/'hft_tail.cpp'),'-o',str(D/'hft_tail.so')],check=True)
print('Original HFT01 sha256',hashlib.sha256(P.read_bytes()).hexdigest())
print('Tail source sha256',hashlib.sha256((D/'hft_tail.cpp').read_bytes()).hexdigest())
