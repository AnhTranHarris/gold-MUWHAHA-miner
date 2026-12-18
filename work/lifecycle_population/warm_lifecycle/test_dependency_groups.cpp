#include "dependency_groups.hpp"
#include <cassert>
#include <iostream>
static int seen=0;
static int handler(const tlgroup::Call* rows,int n){
 assert(n==2);
 for(int k=0;k<n;++k){assert(rows[k].i[0]==42+k);auto* p=static_cast<const int*>(rows[k].in[0]);auto* o=static_cast<int*>(rows[k].out[0]);assert(*p==100+k);*o=*p+17;++seen;}
 return 1;
}
int main(){
 int original=1,different=2,in[]={100,101},out[]={0,0};
 assert(hg_dependency_abi()==sizeof(tlgroup::Call));assert(hg_dependency_bind(19,&original,handler,1));
 assert(tlgroup::active(19,&original));assert(!tlgroup::active(19,&different));
 tlgroup::Group g;g.begin();assert(!g.ready);g.calls.resize(2);
 for(int k=0;k<2;++k){g.calls[k]={};g.calls[k].i[0]=42+k;g.calls[k].in[0]=in+k;g.calls[k].out[0]=out+k;}
 g.emit(19,&original);assert(seen==2&&out[0]==117&&out[1]==118);
 uint64_t stats[15]{};assert(hg_dependency_stats(stats,15));assert(stats[0]==1&&stats[1]==2&&stats[2]==1);
 float a[]={1.25f,2.f};tlgroup::check(19,a,a,2);
 float b[]={1.25f,2.01f};bool rejected=false;try{tlgroup::check(19,a,b,2);}catch(const std::logic_error&){rejected=true;}assert(rejected);
 rejected=false;try{g.emit(19,&different);}catch(const std::logic_error&){rejected=true;}assert(rejected&&seen==2);
 g.ready=true;g.rows.emplace_back();g.begin();assert(!g.ready&&g.rows.empty());std::cout<<"dependency group ABI, row order, binding identity, geometry mismatch rejection and reset PASS\n";
}
