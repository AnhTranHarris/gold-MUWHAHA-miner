"""Derive persistent route kernels directly from original source expressions.
No learned coefficient or admission rule is changed."""
from pathlib import Path
import subprocess,hashlib
D=Path(__file__).resolve().parent; W=D.parent/'runtime/triple_ledger_cumulative'
a=(W/'original_v10/router.cpp').read_text(); b=(W/'original_v11/router.cpp').read_text()
def replace(s,x,y):
 assert s.count(x)==1,x
 return s.replace(x,y)
a=a[a.index('struct Cell'):];a=a.replace('extern "C" int route10(int n,','int step(State*state,int n,')
a=replace(a,'double threshold,int type,int8_t*out){','double threshold,int type,int stride){')
a=replace(a,'if(n<=0)return 0;array<array<Cell,263>,2> mem{};int64_t slots[3]={-1,-1,-1};int j=0,count=0;double ema=0.,prior=0.;int64_t prev=dt[0];','if(n<=0||n!=state->done+1)return -10;auto&mem=state->mem;auto&slots=state->slots;auto&j=state->j;auto&count=state->count;auto&ema=state->ema;auto&prior=state->prior;auto&prev=state->prev;auto&out=state->out;if(!state->done)prev=dt[0];out.push_back(-1);')
a=replace(a,'for(int i=0;i<n;i++){out[i]=-1;const float*p=x+8*i;','for(int i=state->done;i<n;i++){out[i]=-1;const float*p=x+stride*i;')
a=replace(a,'x[8*j+2+a]','x[stride*j+2+a]')
a=replace(a,'}return count;}','}state->done=n;return out.back();}')
a=replace(a,'int step(State*state', 'struct State{array<array<Cell,263>,2> mem{};int64_t slots[3]={-1,-1,-1};int j=0,count=0,done=0;double ema=0.,prior=0.;int64_t prev=0;vector<int8_t>out;};\nint step(State*state') 
# Remove unrelated merge functions from the generated variant; parent binary remains untouched.
b=b[b.index('extern "C" int admission'):b.index('// Two chronological candidate streams')]
b=replace(b,'extern "C" int admission(int n,','int admission(Admission*state,int n,')
b=replace(b,'double threshold,int8_t*out){','double threshold,int stride){')
b=replace(b,'array<int64_t,3> slot{-1,-1,-1};int count=0;','if(n!=state->done+1)return -10;auto&slot=state->slot;int count=0;int8_t out[1];')
b=replace(b,'for(int i=0;i<n;i++){out[i]=-1;int s=side[i];','for(int i=state->done;i<n;i++){out[0]=-1;int s=side[i];')
b=b.replace('score[2*i+s]','score[stride*i+s]',2)
b=replace(b,'out[i]=s;count++;}return count;','out[0]=s;count++;}state->done=n;return out[0];')
b='struct Admission{array<int64_t,3> slot{-1,-1,-1};int done=0;};\n'+b
b=replace(b,'extern "C" int adaptive(int n,','int adaptive(State*state,int n,')
b=replace(b,'double threshold,double flip,int matched,int8_t*out){','double threshold,double flip,int matched,int stride){')
b=replace(b,'array<array<Cell,256>,4> book{};array<int64_t,3> slot{-1,-1,-1};int j=0,count=0;','if(n!=state->done+1)return -10;auto&book=state->book;auto&slot=state->slot;auto&j=state->j;auto&count=state->count;auto&out=state->out;out.push_back(-1);')
b=replace(b,'for(int i=0;i<n;i++){out[i]=-1;while(j<i','for(int i=state->done;i<n;i++){out[i]=-1;while(j<i')
for x,y in [('win[2*j+s]','win[stride*j+s]'),('cash[2*j+s]','cash[stride*j+s]'),('adv[i]','adv[stride*i]'),('score[2*i+s]','score[stride*i+s]')]:b=replace(b,x,y)
# trajectory codes stored as float32 in static matrices; conversion performed once in Python as original.
b=replace(b,'}return count;','}state->done=n;return out.back();')
b=replace(b,'int adaptive(State*state','struct State{array<array<Cell,256>,4> book{};array<int64_t,3> slot{-1,-1,-1};int j=0,count=0,done=0;vector<int8_t>out;};\nint adaptive(State*state')
src='''#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
namespace v10 {
'''+a+'''
}
namespace v11 {
'''+b+'''
}
extern "C" {
void* route_create(int kind){if(kind==10)return new v10::State();if(kind==11)return new v11::Admission();if(kind==12)return new v11::State();return nullptr;}
void route_free(void*p,int kind){if(kind==10)delete static_cast<v10::State*>(p);else if(kind==11)delete static_cast<v11::Admission*>(p);else if(kind==12)delete static_cast<v11::State*>(p);}
int route10_next(void*st,int n,const int64_t*dt,const int64_t*t,const int32_t*g,const int8_t*bs,const int8_t*pa,const float*x,const int32_t*y,const int32_t*valid,double threshold,int type,int stride){auto* z=static_cast<v10::State*>(st);if(z->done>=n)return -10;for(int i=z->done+1;i<n;++i){int v=v10::step(z,i,dt,t,g,bs,pa,x,y,valid,threshold,type,stride);if(v< -1)return v;}auto shadow=*z;return v10::step(&shadow,n,dt,t,g,bs,pa,x,y,valid,threshold,type,stride);}
int route11_next(void*st,int n,const int64_t*dt,const int64_t*t,const int8_t*s,const float*x,double threshold,int stride){auto* z=static_cast<v11::Admission*>(st);if(z->done>=n)return -10;for(int i=z->done+1;i<n;++i){int v=v11::admission(z,i,dt,t,s,x,threshold,stride);if(v< -1)return v;}auto shadow=*z;return v11::admission(&shadow,n,dt,t,s,x,threshold,stride);}
int adaptive11_next(void*st,int n,const int64_t*dt,const int64_t*t,const int8_t*base,const int8_t*parent,const float*score,const float*win,const float*cash,const float*adv,const uint16_t*code,const int32_t*y,const int32_t*valid,double threshold,double flip,int matched,int stride){auto* z=static_cast<v11::State*>(st);if(z->done>=n)return -10;for(int i=z->done+1;i<n;++i){int v=v11::adaptive(z,i,dt,t,base,parent,score,win,cash,adv,code,y,valid,threshold,flip,matched,stride);if(v< -1)return v;}auto shadow=*z;return v11::adaptive(&shadow,n,dt,t,base,parent,score,win,cash,adv,code,y,valid,threshold,flip,matched,stride);}
}
'''
(D/'native_routes.cpp').write_text(src)
subprocess.run(['g++','-O3','-std=c++17','-fPIC','-shared','-fno-fast-math','-ffp-contract=off',str(D/'native_routes.cpp'),'-o',str(D/'native_routes.so')],check=True)
