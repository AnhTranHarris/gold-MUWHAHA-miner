#include "path.hpp"
#include "../LN36/outcome.hpp"
int main(int argc,char**argv){try{if(argc!=4)return 2;auto q=load<Quote>(argv[1]);auto t=load<I>(argv[2]);std::ofstream o(argv[3],std::ios::binary);PathState s;size_t j=0;for(I z:t){while(j<q.size()&&q[j].t<=z)s.observe(q[j++]);if(j==0||q[j-1].t!=z)throw std::runtime_error("missing quote");auto x=s.features();o.write((char*)x.data(),sizeof(x));}return o?0:3;}catch(std::exception&e){std::cerr<<e.what()<<'\n';return 4;}}
