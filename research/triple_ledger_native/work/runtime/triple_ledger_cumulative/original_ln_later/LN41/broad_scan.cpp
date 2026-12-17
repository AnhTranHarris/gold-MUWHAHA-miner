#include "../LN36/runtime.hpp"
#include <fstream>
#include <iostream>
#pragma pack(push,1)
struct Record{I ord,t;float x[124];};
#pragma pack(pop)
int main(int argc,char**argv){try{if(argc!=4)return 2;std::ifstream in(argv[1],std::ios::binary);std::ofstream out(argv[2],std::ios::binary);if(!in||!out)return 3;MarketRuntime r;Quote q{};I n=0,step=std::stoll(argv[3]);if(step<=0)return 2;MarketRuntime::Snapshot s{};while(in.read((char*)&q,sizeof(q))){r.observe(q);if(r.snapshot(s,false)){if(n++%step==0){Record v{};v.ord=r.ord;v.t=s.t;std::copy(s.x.begin(),s.x.end(),v.x);out.write((char*)&v,sizeof(v));}}}std::cerr<<n<<" candidate observations; "<<r.ord+1<<" quotes\n";return out?0:4;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 5;}}
