#include "source_records.hpp"
#include <cassert>
#include <cstdio>
using namespace tl_source_records;
struct Large {int64_t decision=-1;char payload[59000]{};};
int main(){
 Sparse<Large> s;s.resize(100000000);assert(s.resident()==0);
 s.activate(3).decision=100;s.activate(500000).decision=101;
 assert(s.peak==2&&s.contains(3)&&!s.contains(4));s.pop_front();
 assert(!s.contains(3)&&s.at(500000).decision==101);try{s.at(3);assert(false);}catch(const std::out_of_range&){}
 try{s.activate(3);assert(false);}catch(const std::logic_error&){}
 Sequence<int> p;for(int i=0;i<1000000;i++){p.push_back(i);if(p.resident()>10)p.pop_front();}
 assert(p.size()==1000000&&p.resident()==10&&p.peak==11&&!p.contains(0)&&p[999999]==999999);
 try{p[0];assert(false);}catch(const std::out_of_range&){}
 puts("PASS sparse capacity 100M, 2 allocated; sequence 1M identities with 10 resident; expired reads and reused identities fail closed");
}
