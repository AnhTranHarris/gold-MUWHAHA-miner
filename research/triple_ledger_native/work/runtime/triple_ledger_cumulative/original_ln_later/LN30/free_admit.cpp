#include <cstdint>
#include <iostream>
#include <fstream>
#include <cmath>
#include <algorithm>
#include <stdexcept>
// Binary input: decision time, modeled fill timestamp (metadata), BUY and SELL score.
// Decoder decisions use only decision time and scores, no fill timestamp/ledger.
#pragma pack(push,1)
struct Q { int64_t t,f; float buy,sell;};
#pragma pack(pop)
int main(int argc,char**argv){if(argc!=4)return 2;std::ifstream in(argv[1],std::ios::binary);double th=std::stod(argv[2]);int64_t cd=std::stoll(argv[3]),last=-1000000000000000LL,prev=-1;Q q;while(in.read(reinterpret_cast<char*>(&q),sizeof q)){if(q.t<=prev||!std::isfinite(q.buy)||!std::isfinite(q.sell))return 3;prev=q.t;float s=std::max(q.buy,q.sell);if(s>=th&&q.t-last>=cd){int side=q.buy>=q.sell?1:-1;std::cout<<q.t<<','<<q.f<<','<<side<<'\n';last=q.t;}}return in.eof()&&in.gcount()==0?0:4;}
