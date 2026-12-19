#include "source_month.hpp"
#include <cassert>
#include <random>
#include <iostream>
int baseline(int64_t ms){if(hgsource::active)return hgsource::select(*hgsource::active,ms)-1;std::time_t s=std::time_t(ms/1000);std::tm v{};if(!gmtime_r(&s,&v))throw std::runtime_error("source month");return (v.tm_year+1900)*12+v.tm_mon;}
int main(){std::mt19937_64 rng(0x42042);int n=0;auto check=[&](int64_t ms){bool a=false,b=false;int x=0,y=0;try{x=baseline(ms);a=true;}catch(...){}try{y=aovl_source_month(ms);b=true;}catch(...){}assert(a==b&&(!a||x==y));++n;};
 for(int i=0;i<300000;i++){int64_t t=int64_t(rng()%6311520000000ULL)-3155760000000LL;check(t);check(t+24);check(t-1);check(t+86400000);check(t);}
 for(int i=-2500;i<=2500;i++){int64_t t=int64_t(i)*86400000;check(t-1001);check(t-1000);check(t-999);check(t-1);check(t);check(t+1);}
 hgsource::Catalog empty,c={{-100000,11},{100000,5},{170000,7},{2000000,42}},d={{-10000000,4},{0,2},{100,1},{120,9}};
 {hgsource::Scope s(c);for(int i=0;i<50000;i++){int64_t t=int64_t(rng()%4000000)-800000;check(t);check(t+20);check(-100001);check(100000);check(1999999);check(2000000);if(i%10==0){hgsource::Scope inner(d);check(t);check(-100);check(99);check(100);check(119);check(120);{hgsource::Scope clear(empty);check(t);check(0);}check(120);}}check(2000000);}
 check(0);std::cout<<"{\"source_identity_checks\":"<<n<<",\"exact\":true}\n";
}
