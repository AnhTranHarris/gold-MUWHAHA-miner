#include "dual_ledger.hpp"
#include <cassert>
#include <iostream>
int main(){
 hg41::TimedSlots<int> v;v.resize(1000000);
 for(size_t k=0;k<10000;k++){auto t=int64_t(k)*1000;v.open(k,t)=int(k);assert(v.at(k)==int(k));assert(v.resident()<=121);if(k>=121)assert(!v.contains(k-121));}
 v.expire(9999000+120000);assert(v.resident()==1);
 v.expire(9999000+120001);assert(v.resident()==0);
 bool blocked=false;try{v.at(9999);}catch(const std::out_of_range&){blocked=true;}assert(blocked);
 std::cout<<"PASS timed slots: 10000 ordinals, 1M capacity, 121 maximum resident; exact boundary\n";
}
