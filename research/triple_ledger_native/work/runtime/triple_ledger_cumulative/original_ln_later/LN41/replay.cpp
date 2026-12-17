#include "forward41.hpp"
#include <fstream>
#include <iostream>
#pragma pack(push,1)
struct Rec{I ord,t;float p,q;int side,admit;};
#pragma pack(pop)
int main(int argc,char**argv){try{if(argc!=8)return 2;std::ifstream in(argv[1],std::ios::binary);std::ofstream out(argv[2],std::ios::binary);if(!in||!out)return 3;double th=std::stod(argv[5]);I limit=std::stoll(argv[6]);std::string mode=argv[7];Quote q{};I ord=-1;bool all=std::string(argv[4])!="admit";if(mode=="union"){Forward41 e(argv[3],argv[4],th);while((limit<0||ord+1<limit)&&in.read((char*)&q,sizeof(q))){++ord;auto a=e.observe(q);if(a.side){Rec z{a.ord,a.t,a.buy,a.sell,a.side,int(a.admit)};out.write((char*)&z,sizeof(z));}}}else if(mode=="broad"){Broad41 e(argv[3],th);while((limit<0||ord+1<limit)&&in.read((char*)&q,sizeof(q))){++ord;auto a=e.observe(q);if(a.side&&(all||a.admit)){Rec z{a.ord,a.t,a.d,a.c,a.side,int(a.admit)};out.write((char*)&z,sizeof(z));}}}else return 2;std::cerr<<"quotes="<<ord+1<<'\n';return out?0:4;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 5;}}
