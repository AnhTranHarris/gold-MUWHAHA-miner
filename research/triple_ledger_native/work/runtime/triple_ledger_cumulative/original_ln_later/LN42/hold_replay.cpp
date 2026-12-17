#include "hold.hpp"
#include <fstream>
#include <iostream>
#include <vector>
#pragma pack(push,1)
struct Key{I ord;int side;};
struct Out{I ord,age,requested;int mark,mae,status;};
#pragma pack(pop)
template<class T> std::vector<T> read(const char*p){std::ifstream f(p,std::ios::binary|std::ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw std::runtime_error(p);std::vector<T>a(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),n))throw std::runtime_error("read");return a;}
int main(int argc,char**argv){if(argc!=7)return 2;auto q=read<Quote>(argv[1]);auto keys=read<Key>(argv[2]);std::ofstream out(argv[3],std::ios::binary);HoldController42 c;c.mode=std::stoi(argv[4]);c.policy.margin=std::stod(argv[6]);std::ifstream f(argv[5]);for(auto &r:c.policy.coeff)for(auto&v:r)if(!(f>>v))return 4;for(auto k:keys){if(k.ord<0||size_t(k.ord)>=q.size()||(k.side!=1&&k.side!=-1))return 3;c.start(q[k.ord],k.side);for(size_t j=size_t(k.ord)+1;j<q.size()&&!c.closed&&!c.deadline_failure;++j){c.timer(q[j].t);c.quote(q[j],I(j));}Out a{c.exit_ord,c.exit_age,c.requested,c.exit_mark,c.exit_mae,c.closed?1:c.deadline_failure?-1:0};out.write((char*)&a,sizeof(a));}return out?0:5;}
