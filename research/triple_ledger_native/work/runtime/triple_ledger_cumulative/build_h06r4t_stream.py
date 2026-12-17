from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
W=Path(__file__).resolve().parent
s=(W/'original_h06r_cycle4t/H06R4T/trace.cpp').read_text()
update=s[s.index(' double b=q[i].b,a=q[i].a,sp=a-b,dm=i?'):s.index(' if(f[j]-1!=i)continue;')]
reason=s[s.index('int reason=0;',s.index(' if(f[j]-1!=i)continue;')):s.index(' while(j<N&&f[j]-1==i)')]
assert 'dc[s][c][h].add' in update and 'buy_recovery' in reason
extra='''
struct H06R4TStream {
 vector<Q> q; array<Window,4>w{Window(2000),Window(10000),Window(30000),Window(120000)};
 double es=0,ea=0,em=0; DC dc[2][2][4]; int hs[4]={5,15,45,120}; int next=0;
 int step(const Q* data,int f,float* dc_out,float* x_out,int* group){
  if(f<1||f<next)return 0;
  if(q.empty())es=data[0].a-data[0].b;
  q.insert(q.end(),data+q.size(),data+f);
  for(int i=next;i<f;i++){
'''+update+'''
  }
  next=f; int i=f-1;
  double b=q[i].b,a=q[i].a,sp=a-b,dm=i?.5*(b+a-q[i-1].b-q[i-1].a):0;
'''+reason+'''
  emitfeat(q,i,w,es,ea,em,x_out);emit(q,i,dc,dc_out);*group=reason;return 1;
 }
};
extern "C" void* h06r4t_stream_new(){return new H06R4TStream;}
extern "C" void h06r4t_stream_free(void*p){delete static_cast<H06R4TStream*>(p);}
extern "C" int h06r4t_stream_step(void*p,const Q* data,int f,float*d,float*x,int*g){try{return p&&data&&static_cast<H06R4TStream*>(p)->step(data,f,d,x,g);}catch(...){return 0;}}
'''
with TemporaryDirectory() as td:
 p=Path(td)/'trace.cpp';p.write_text(s+'\n'+extra)
 subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(p),'-o',str(W/'h06r4t_incremental_trace.so')],check=True)
