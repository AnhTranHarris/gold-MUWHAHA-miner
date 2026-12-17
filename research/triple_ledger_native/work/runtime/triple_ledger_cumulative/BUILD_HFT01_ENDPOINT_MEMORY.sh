#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python - <<'PY'
from pathlib import Path
for suffix,src in [('signed','original_hft/HFT01/native.cpp'),('loss','hft01_loss_observer.cpp')]:
 s=Path(src).read_text()
 a='const float*thr,int mode,int memory,int*out,int64_t*diag)'; b='const float*thr,int mode,int memory,int*out,int64_t*diag,const int*end_exclusive)'
 assert s.count(a)==1
 s=s.replace(a,b).replace('extern "C" void replay(', 'extern "C" void replay_bounded(')
 a='int a=f[i],e=endpath(q,n,a),z=fill(q,a,r,e,0);'; b='int a=f[i],limit=std::min(n,end_exclusive[i]),e=endpath(q,limit,a),z=fill(q,a,r,e,0);'
 assert s.count(a)==1;s=s.replace(a,b)
 a='if(e+1<n&&q[e+1].t>q[a].t+30000&&q[e+1].t-q[e].t<=2000){int best';b='if(e+1<limit&&q[e+1].t>q[a].t+30000&&q[e+1].t-q[e].t<=2000){int best'
 assert s.count(a)==1;s=s.replace(a,b)
 a='if(off[i+1]>off[i])ev.push({f[i]+O[off[i]],i,off[i]});';b='if(off[i+1]>off[i]&&f[i]+O[off[i]]<end_exclusive[i])ev.push({f[i]+O[off[i]],i,off[i]});'
 assert s.count(a)==1;s=s.replace(a,b)
 a='if(row+1<off[i+1])ev.push({a+O[row+1],i,row+1});';b='if(row+1<off[i+1]&&a+O[row+1]<end_exclusive[i])ev.push({a+O[row+1],i,row+1});'
 assert s.count(a)==1;s=s.replace(a,b)
 Path(f'hft01_endpoint_{suffix}.cpp').write_text(s)
PY
for kind in signed loss; do g++ -O3 -std=c++17 -shared -fPIC "hft01_endpoint_${kind}.cpp" -o "hft01_endpoint_${kind}.so"; done
