#include "event43.hpp"
#include <fstream>
#include <vector>
#include <iostream>
#pragma pack(push,1)
struct Key{I ord;int side;};struct Row{float x[Event43::N],d05,d15;int barrier;};
#pragma pack(pop)
template<class T>std::vector<T> read(const char*p){std::ifstream f(p,std::ios::binary|std::ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw std::runtime_error(p);std::vector<T>a(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),n))throw std::runtime_error("read");return a;}
int main(int argc,char**argv){if(argc!=4)return 2;auto q=read<Quote>(argv[1]);auto keys=read<Key>(argv[2]);std::ofstream out(argv[3],std::ios::binary);for(size_t i=0;i<keys.size();++i){auto k=keys[i];Event43 e;e.start(q[k.ord],k.side);I due=q[k.ord].t+30000;size_t j05=k.ord+1,j15=j05;unsigned count=0;for(size_t j=k.ord+1;j+1<q.size()&&q[j].t<due-2000;++j){e.observe(q[j]);if(!e.evaluation(q[j]))continue;if((++count%3)!=0)continue;I t=q[j].t;while(j05<q.size()&&q[j05].t<t+500)++j05;while(j15<q.size()&&q[j15].t<t+1500)++j15;j05=std::max(j05,j+1);j15=std::max(j15,j+1);if(j15>=q.size()||q[j15].t>due||q[j+1].t-t>2000||q[j15].t-t>3500)continue;int close=e.st.h.value(q[j+1]),v05=e.st.h.value(q[j05]),v15=e.st.h.value(q[j15]);int barrier=0;for(size_t u=j+2;u<=j15;++u){int d=e.st.h.value(q[u])-close;if(d>=25){barrier=1;break;}if(d<=-25){barrier=-1;break;}}Row r{};auto x=e.features();std::copy(x.begin(),x.end(),r.x);r.d05=(v05-close)/100.f;r.d15=(v15-close)/100.f;r.barrier=barrier;int64_t source_path=int64_t(i);out.write((char*)&source_path,sizeof(source_path));out.write((char*)&r,sizeof(r));}}return out?0:3;}
