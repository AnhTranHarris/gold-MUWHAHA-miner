#include "event_hold.hpp"
#include <fstream>
#include <vector>
#pragma pack(push,1)
struct Key{I ord;int side;};struct Out{I ord,age,requested;int mark,mae,status;};
#pragma pack(pop)
template<class T> std::vector<T> read(const char*p){std::ifstream f(p,std::ios::binary|std::ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw std::runtime_error(p);std::vector<T>a(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),n))throw std::runtime_error("read");return a;}
int main(int argc,char**argv){if(argc!=4)return 2;auto q=read<Quote>(argv[1]);auto keys=read<Key>(argv[2]);std::ofstream out(argv[3],std::ios::binary);for(auto k:keys){std::array<EventHold42,4> e;for(int i=0;i<4;++i){e[i].mode=i;e[i].start(q[k.ord],k.side);}for(size_t j=size_t(k.ord)+1;j<q.size();++j){bool all=true;for(auto &v:e){if(v.closed||v.failed)continue;all=false;v.timer(q[j].t);v.quote(q[j],I(j));}if(all)break;}for(auto&v:e){Out a{v.exit_ord,v.age,v.requested,v.mark,v.mae,v.closed?1:v.failed?-1:0};out.write((char*)&a,sizeof(a));}}return out?0:3;}
