#include "voter.hpp"
#include <fstream>
#include <iostream>
#include <vector>
#pragma pack(push,1)
struct Input{std::int64_t ord,t;int sides[4];};
struct Output{std::int64_t ord;int side;};
#pragma pack(pop)
int main(int argc,char**argv){if(argc!=5)return 2;std::ifstream f(argv[1],std::ios::binary);std::ofstream o(argv[2],std::ios::binary);EntryVoter v(std::stoi(argv[3]),std::stoi(argv[4])!=0);Input x{};std::int64_t prev=-1;while(f.read((char*)&x,sizeof(x))){if(x.ord<=prev)return 3;prev=x.ord;int d=v.decide(x.t,{x.sides[0],x.sides[1],x.sides[2],x.sides[3]});if(d){Output y{x.ord,d};o.write((char*)&y,sizeof(y));}}return o&&f.eof()?0:4;}
