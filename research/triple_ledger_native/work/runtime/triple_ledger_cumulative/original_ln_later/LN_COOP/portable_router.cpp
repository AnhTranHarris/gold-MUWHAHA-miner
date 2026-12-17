#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <array>
using namespace std;
struct Node{int f,l,r,missing;double v;};
struct Forest{vector<vector<Node>> trees;explicit Forest(const char*path){ifstream f(path);int cls,n;f>>cls>>n;if(cls!=1||n<=0)throw runtime_error("model header");trees.resize(n);for(auto&tr:trees){int k;f>>k;tr.resize(k);for(auto&z:tr)f>>z.f>>z.l>>z.r>>z.missing>>z.v;}if(!f)throw runtime_error("model input");}double score(const float*x)const{double s=0;for(auto&tr:trees){int k=0;while(tr[k].f>=0){auto&n=tr[k];float v=x[n.f];k=(isnan(v)?n.missing:v<=n.v)?n.l:n.r;}s+=tr[k].v;}return 1/(1+exp(-s));}};
// Receives only observed event-time features, no target ledger or simulated fill timestamp.
struct Row{int64_t t;array<float,58> x;};static_assert(sizeof(Row)==240);
int main(int argc,char**argv){if(argc!=5)return 2;Forest m(argv[1]);ifstream in(argv[2],ios::binary);ofstream out(argv[3],ios::binary);ofstream decisions(string(argv[3])+".indices",ios::binary);double threshold=stod(argv[4]);int64_t last=-1000000000000000000LL,t=-1;double best=-1;int64_t idx=0,bestidx=-1;auto flush=[&](){if(bestidx>=0&&best>=threshold&&t-last>=1500){decisions.write((char*)&bestidx,8);last=t;}};Row r;while(in.read((char*)&r,sizeof(r))){if(r.t<t)throw runtime_error("time order");if(r.t!=t){flush();t=r.t;best=-1;bestidx=-1;}double s=m.score(r.x.data());out.write((char*)&s,8);if(s>best){best=s;bestidx=idx;}idx++;}flush();if(!in.eof()||!out||!decisions)return 3;}
