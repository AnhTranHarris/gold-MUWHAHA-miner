#include "clean_path.hpp"
#include <fstream>
#include <iostream>
#include <vector>
#pragma pack(push,1)
struct Key {I ord;int votes[4];};
#pragma pack(pop)
template<class T> std::vector<T> read(const char*p){std::ifstream f(p,std::ios::binary|std::ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw std::runtime_error(p);std::vector<T>a(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),n))throw std::runtime_error("read");return a;}
int main(int argc,char**argv){if(argc!=4)return 2;auto q=read<Quote>(argv[1]);auto keys=read<Key>(argv[2]);std::ofstream o(argv[3],std::ios::binary);for(auto k:keys){if(k.ord<0||size_t(k.ord)>=q.size())return 3;std::array<int,4> v{k.votes[0],k.votes[1],k.votes[2],k.votes[3]};for(int s:{1,-1}){auto x=CleanPath::features(q,k.ord,s,v);o.write((char*)x.data(),sizeof(x));}}return o?0:4;}
