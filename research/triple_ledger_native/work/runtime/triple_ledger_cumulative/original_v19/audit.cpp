#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace std;
struct Q{int64_t t;int32_t b,a;};struct G{int32_t valid,b,s;};
template<class T>vector<T>read(const char*p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);auto n=f.tellg();vector<T>v(n/sizeof(T));f.seekg(0);f.read((char*)v.data(),n);return v;}
int main(int argc,char**argv){auto q=read<Q>(argv[1]);auto ix=read<int32_t>(argv[2]);ofstream o(argv[3],ios::binary);for(int f:ix){if(f<=0||f>=int(q.size()))throw runtime_error("fill");G g{0,-100000,-100000};int j=f+1;int64_t gap=0;for(;j<(int)q.size()&&q[j].t-q[f].t<=30000;j++){gap=max(gap,q[j].t-q[j-1].t);g.b=max(g.b,q[j].b-q[f].a-2);g.s=max(g.s,q[f].b-q[j].a-2);}if(j<(int)q.size()&&j>f+1&&max(gap,q[j].t-q[j-1].t)<=2000)g.valid=1;o.write((char*)&g,sizeof g);}cout<<ix.size()<<endl;}
