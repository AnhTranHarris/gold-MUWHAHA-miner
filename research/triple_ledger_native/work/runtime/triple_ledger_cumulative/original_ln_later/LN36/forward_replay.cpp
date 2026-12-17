#include "forward.hpp"
#include <fstream>
#include <iostream>
using namespace std;
int main(int argc,char**argv){try{if(argc<6)return 2;ifstream in(argv[1],ios::binary);ofstream o(argv[2],ios::binary);Forward forward(argv[3],argv[4],stod(argv[5]));I limit=argc>6?stoll(argv[6]):INT64_MAX;Quote q{},next{};MarketRuntime r;MarketRuntime::Snapshot s{};if(!in.read((char*)&q,sizeof(q)))return 3;size_t n=0,total=0,peak=0;while(true){if(q.t>limit)break;r.observe(q);peak=max(peak,r.history.size());if(!in.read((char*)&next,sizeof(next)))break;if(q.t!=next.t&&r.snapshot(s)){auto d=forward.decide(s);++total;if(d.admit){o.write((char*)&d.t,8);o.write((char*)&d.side,4);o.write((char*)&d.score,4);++n;}}q=next;}cerr<<"admitted="<<n<<" snapshots="<<total<<" max_history="<<peak<<" max_virtual="<<r.memory.max_size<<'\n';return o?0:4;}catch(exception&e){cerr<<e.what()<<'\n';return 5;}}
