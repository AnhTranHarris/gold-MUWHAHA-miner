#include "impulse.hpp"
#include <fstream>
#include <iostream>
#include <vector>
#include <limits>
using namespace std;
template<class T> vector<T> load(const char*p){ifstream f(p,ios::binary|ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw runtime_error(p);vector<T> v(size_t(n)/sizeof(T));f.seekg(0);if(n&&!f.read((char*)v.data(),n))throw runtime_error("read");return v;}
int main(int argc,char**argv){try{if(argc<4)return 2;auto q=load<Quote>(argv[1]);auto t=load<I>(argv[2]);ofstream o(argv[3],ios::binary);Impulse f;size_t j=0,n=0;I limit=argc>4?stoll(argv[4]):numeric_limits<I>::max();for(I target:t){if(target>limit)break;while(j<q.size()&&q[j].t<=target)f.observe(q[j++]);if(!f.init||f.last.t!=target)throw runtime_error("missing query quote");auto x=f.features();o.write((char*)x.data(),sizeof(x));++n;}cerr<<"rows="<<n<<" quotes="<<j<<"\n";return o?0:3;}catch(exception&e){cerr<<e.what()<<'\n';return 4;}}
