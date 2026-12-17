#include "hold.hpp"
#include <fstream>
#include <iostream>
#include <vector>
#pragma pack(push,1)
struct Key{I ord;int side;};
struct Stage {float x[Hold42::N];int mark,age,observed,peak,mae;I ord;};
struct Result {int valid,best,mae,best_age;I best_ord;int first50,first100;Stage stage[Hold42::S];};
#pragma pack(pop)
template<class T> std::vector<T> read(const char*p){std::ifstream f(p,std::ios::binary|std::ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw std::runtime_error(p);std::vector<T>a(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),n))throw std::runtime_error("read");return a;}
int main(int argc,char**argv){if(argc!=4)return 2;auto q=read<Quote>(argv[1]);auto k=read<Key>(argv[2]);std::ofstream out(argv[3],std::ios::binary);for(auto a:k){if(a.ord<0||size_t(a.ord)>=q.size()||(a.side!=1&&a.side!=-1))return 3;auto e=q[a.ord];Hold42 h;h.start(e,a.side);Result z{};z.best_ord=-1;z.mae=h.mark;for(auto& st:z.stage){st.ord=-1;st.age=-1;}size_t j=size_t(a.ord)+1;I due=e.t+30000;bool gap=false;for(int i=0;i<Hold42::S;++i){I t=e.t+Hold42::clock[i];while(j<q.size()&&q[j].t<t){if(q[j].t-h.last.t>MAX_GAP)gap=true;h.observe(q[j]);int v=h.mark;if(z.best_ord<0||v>z.best){z.best=v;z.best_ord=I(j);z.best_age=int(q[j].t-e.t);}z.mae=std::min(z.mae,v);if(!z.first50&&std::abs(v)>=50)z.first50=v>=50?1:-1;if(!z.first100&&std::abs(v)>=100)z.first100=v>=100?1:-1;++j;}
 z.stage[i].observed=h.mark;z.stage[i].peak=h.peak;z.stage[i].mae=h.trough;auto x=h.features(t);std::copy(x.begin(),x.end(),z.stage[i].x);if(j<q.size()&&q[j].t<=due){z.stage[i].mark=h.value(q[j]);z.stage[i].ord=I(j);z.stage[i].age=int(q[j].t-e.t);z.stage[i].mae=std::min(z.stage[i].mae,z.stage[i].mark);}}
 while(j<q.size()&&q[j].t<=due){if(q[j].t-h.last.t>MAX_GAP)gap=true;h.observe(q[j]);int v=h.mark;if(z.best_ord<0||v>z.best){z.best=v;z.best_ord=I(j);z.best_age=int(q[j].t-e.t);}z.mae=std::min(z.mae,v);if(!z.first50&&std::abs(v)>=50)z.first50=v>=50?1:-1;if(!z.first100&&std::abs(v)>=100)z.first100=v>=100?1:-1;++j;}
 z.valid=!gap&&z.best_ord>=0&&((j<q.size()&&q[j].t-h.last.t<=MAX_GAP)||h.last.t==due)&&z.stage[Hold42::S-1].ord>=0;out.write((char*)&z,sizeof(z));}return out?0:4;}
