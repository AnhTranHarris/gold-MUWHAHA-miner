#include "runtime.hpp"
#include <fstream>
#include <iostream>
using namespace std;
int main(int argc,char**argv){if(argc<3)return 2;ifstream in(argv[1],ios::binary);ofstream o(argv[2],ios::binary);I limit=argc>3?stoll(argv[3]):INT64_MAX;Quote q{},next{};MarketRuntime r;MarketRuntime::Snapshot s{};if(!in.read((char*)&q,sizeof(q)))return 3;size_t n=0;while(true){if(q.t>limit)break;r.observe(q);if(!in.read((char*)&next,sizeof(next)))break;if(q.t!=next.t&&r.snapshot(s)){o.write((char*)&s.t,8);o.write((char*)&s.channel,4);o.write((char*)s.x.data(),s.x.size()*4);++n;}q=next;}cerr<<"rows="<<n<<" retained_quotes="<<r.history.size()<<" virtual="<<r.memory.max_size<<'\n';return o?0:4;}
