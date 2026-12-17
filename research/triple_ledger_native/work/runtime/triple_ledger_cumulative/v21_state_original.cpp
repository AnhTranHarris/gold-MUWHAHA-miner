#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <vector>
#include <stdexcept>
using namespace std;
struct Q{int64_t t;int32_t b,a;};struct R{int64_t dt,t;int32_t f,valid,mask,pop,idx,y[2],pad;};static_assert(sizeof(R)==48);
template<class T>vector<T> read(const char*p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);auto n=f.tellg();if(n%sizeof(T))throw runtime_error("size");vector<T>v(n/sizeof(T));f.seekg(0);f.read((char*)v.data(),n);if(!f)throw runtime_error("read");return v;}
constexpr int N=972;int sg(double x,double e){return x<-e?0:x>e?2:1;}
vector<uint16_t> states(const vector<Q>&q){vector<uint16_t> out(q.size());double f=0,s=0,v=1,w=1,g=150;for(size_t i=0;i<q.size();i++){int delta=0;if(i){delta=q[i].b+q[i].a-q[i-1].b-q[i-1].a;f=.90*f+.10*delta;s=.995*s+.005*delta;v=.90*v+.10*abs(delta);w=.995*w+.005*abs(delta);g=.98*g+.02*min<int64_t>(2000,q[i].t-q[i-1].t);}int sp=q[i].a-q[i].b;int a=sp<=19?0:sp<=30?1:2,b=sg(f,.12*v),c=sg(s,.08*w),d=g<=130?0:g<=240?1:2,e=sg(delta,0),h=int((q[i].t/3600000%24)/6);out[i]=uint16_t(((((a*3+b)*3+d)*3+e)*3+c)*4+h);}return out;}
int main(int argc,char**argv){auto q=read<Q>(argv[1]);auto out=states(q);ofstream f(argv[2],ios::binary);f.write((char*)out.data(),out.size()*sizeof(uint16_t));}
