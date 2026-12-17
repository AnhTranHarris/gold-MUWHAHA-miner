#include "entry.hpp"
#include <iostream>
#include <fstream>
#pragma pack(push,1)
struct Record{I decision_ord,t;int votes[4],side;};
#pragma pack(pop)
int main(int argc,char**argv){try{if(argc!=6)return 2;std::ifstream in(argv[1],std::ios::binary);std::ofstream out(argv[2],std::ios::binary);if(!in||!out)return 3;Entry40 e(argv[3],std::stoi(argv[4]),false);Quote q{};I ord=-1,limit=std::stoll(argv[5]);while((limit<0||ord+1<limit)&&in.read((char*)&q,sizeof(q))){++ord;auto a=e.observe(q);if(std::any_of(a.votes.begin(),a.votes.end(),[](int x){return x!=0;})){Record r{ord,q.t,{a.votes[0],a.votes[1],a.votes[2],a.votes[3]},a.side};out.write((char*)&r,sizeof(r));}}std::cerr<<"quotes="<<ord+1<<" virtual_peak="<<e.runtime.memory.max_size<<'\n';return out?0:4;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 5;}}
