#include "event_hold.hpp"
#include <fstream>
#include <vector>
#include <iostream>
#include <cstring>
#pragma pack(push,1)
struct Key{I ord;int side;};
#pragma pack(pop)
template<class T> std::vector<T> read(const char*p){std::ifstream f(p,std::ios::binary|std::ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw std::runtime_error(p);std::vector<T>a(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),n))throw std::runtime_error("read");return a;}
int main(int argc,char**argv){if(argc!=3)return 2;auto q=read<Quote>(argv[1]);auto keys=read<Key>(argv[2]);long checks=0;for(size_t n=0;n<keys.size();n+=std::max<size_t>(1,keys.size()/300)){auto k=keys[n];for(I age:{1000,3000,5000,15000,28000}){I cut=q[k.ord].t+age;auto start=q.begin()+k.ord+1;auto end=std::upper_bound(start,q.end(),cut,[](I t,const Quote& x){return t<x.t;});std::vector<Quote> local(start,end);local.push_back({cut+1,1,2});for(int mode=0;mode<4;++mode){EventHold42 a,b;a.mode=b.mode=mode;a.start(q[k.ord],k.side);b.start(q[k.ord],k.side);I i=k.ord;for(auto it=start;it!=q.end()&&it->t<=cut;++it){++i;a.timer(it->t);a.quote(*it,i);}a.timer(cut);i=k.ord;for(auto x:local){if(x.t>cut)break;++i;b.timer(x.t);b.quote(x,i);}b.timer(cut);if(a.pending!=b.pending||a.closed!=b.closed||a.failed!=b.failed||a.requested!=b.requested||a.exit_ord!=b.exit_ord||a.mark!=b.mark||a.mae!=b.mae||a.state.features(cut)!=b.state.features(cut))return 3;++checks;}}}std::cout<<checks<<'\n';}
