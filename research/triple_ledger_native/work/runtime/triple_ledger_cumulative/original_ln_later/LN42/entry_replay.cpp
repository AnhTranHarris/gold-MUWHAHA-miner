#include "forward42.hpp"
#include <fstream>
#include <iostream>
#pragma pack(push,1)
struct Rec{I ord,t;float p,q;int side,admit;};
#pragma pack(pop)
int main(int argc,char**argv){if(argc!=8)return 2;std::ifstream in(argv[1],std::ios::binary);std::ofstream out(argv[2],std::ios::binary);Forward42 e(argv[3],argv[4],argv[5],std::stod(argv[6]),std::stof(argv[7]));Quote q{};while(in.read((char*)&q,sizeof(q))){auto a=e.observe(q);if(a.admit){Rec r{a.ord,a.t,a.buy,a.sell,a.side,int(a.admit)};out.write((char*)&r,sizeof(r));}}return in.eof()&&out?0:3;}
