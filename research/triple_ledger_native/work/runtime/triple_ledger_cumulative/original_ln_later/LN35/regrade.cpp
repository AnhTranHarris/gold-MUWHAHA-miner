#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
#pragma pack(push,1)
struct Event{int64_t time,id;int8_t side;};
#pragma pack(pop)
vector<Event> read(const char* p){ifstream f(p,ios::binary|ios::ate);auto n=f.tellg();if(n<0||n%sizeof(Event))throw 1;vector<Event> a(size_t(n)/sizeof(Event));f.seekg(0);if(n&&!f.read((char*)a.data(),n))throw 2;return a;}
int main(int argc,char**argv){if(argc!=3)return 1;try{auto r=read(argv[1]),p=read(argv[2]);vector<int64_t> ans(p.size(),-1);for(int s:{-1,1}){size_t j=0;for(size_t i=0;i<p.size();++i){if(p[i].side!=s)continue;while(j<r.size()&&(r[j].side!=s||r[j].time<p[i].time-1000))++j;if(j<r.size()&&r[j].time<=p[i].time+1000){ans[i]=r[j].id;++j;}}}cout.write((char*)ans.data(),ans.size()*sizeof(int64_t));return cout?0:3;}catch(...){return 4;}}
