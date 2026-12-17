"""Read-only instrumentation of exact original H02 source functions.
The original evaluation path is unchanged. The exported read-only wrapper
always invokes run(...,train=0); no fit authority exposed in the wrapper.
"""
from pathlib import Path
import subprocess,tempfile
W=Path(__file__).resolve().parent
for family,filename in [('grid','grid.cpp'),('probability','probability.cpp')]:
    s=(W/'original_h02'/filename).read_text()
    mark='extern "C" void run('
    assert s.count(mark)==1
    s=s.replace(mark,'static void original_run(')
    anchor='   for(int k=1;k<K;k++)if(act[k]&&!done[k])'
    assert s.count(anchor)==1
    # The original features, table scores and decisions are copied, not recalculated.
    call='''   if(observe){int32_t header[]={i,u,side,j,j+1,state,ag,mk,rt,fib,equal,pressure,trend,proxy};double x[]={double(v),double(h),double(l),prelo,prehi,tr,lt,ema,var,spread,rr,r,pr,b.an,b.ac,b.aw,b.vn,b.vc};int32_t a[K];for(int k=0;k<K;k++)a[k]=act[k];'''
    if family=='probability':call+='double y[M*5];for(int k=0;k<M;k++){y[k]=score[k];y[M+k]=win[k];y[2*M+k]=recover[k];y[3*M+k]=extend[k];y[4*M+k]=adverse[k];}observe(header,x,keys,y,a);}\n'
    else:call+='observe(header,x,keys,score,a);}\n'
    s=s.replace(anchor,call+anchor)
    s='using Observer=void(*)(const int32_t*,const double*,const int*,const double*,const int32_t*);\nstatic thread_local Observer observe=nullptr;\n'+s
    # The typedef is after stdint, and the wrapper never accepts a training flag.
    s='#include <cstdint>\n'+s
    s+='''\nextern "C" void observe_frozen(const Q*q,int n,const int32_t*f,const int8_t*s,int N,const double*prev,int16_t*req,int32_t*meta,Observer cb){observe=cb;original_run(q,n,f,s,N,prev,nullptr,req,meta,0);observe=nullptr;}\n'''
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'source.cpp';p.write_text(s)
        subprocess.run(['g++','-O2','-std=c++17','-shared','-fPIC',str(p),'-o',str(W/f'h02_{family}_teacher.so')],check=True)
