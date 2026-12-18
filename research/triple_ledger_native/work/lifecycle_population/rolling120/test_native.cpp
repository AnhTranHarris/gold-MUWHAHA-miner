#include "dual_ledger.hpp"
#include "max_loss_ledger.hpp"
#include <cassert>
#include <iostream>
int main(){
 hg41::Ledger a; maxloss::Ledger l;a.init(100000);l.init(100000);
 int id=0;int max_live=0;int j=0;
 auto tick=[&](int64_t ms){a.quote(j,ms,250000,250002);l.quote(j,ms,250000,250002);j++;};
 auto fill=[&](int64_t ms){a.fill(id,j-1,ms,250000,250002,id%2,1);l.fill(id,j-1,ms,250000,250002,id%2,1);++id;};
 auto settle=[&](int64_t ms){a.settle(id-1,j-1,ms,-4);l.settle(id-1,j-1,ms,-4);};
 tick(0);fill(0);tick(1000);settle(1000);
 for(int64_t ms=2000;ms<=120000;ms+=1000)tick(ms);
 assert(a.live_count()==1&&l.live_count()==1);
 tick(120001);assert(a.live_count()==0&&l.live_count()==0);assert(!a.actual.resident());
 bool expired=false;try{a.row_at(0);}catch(const std::out_of_range&){expired=true;}assert(expired);
 auto view=a.view(j-1,120001);for(auto v:view)assert(v==0);
 for(int64_t t=121000;t<3600000;t+=1000){tick(t);if(t%10000==0)fill(t);if(t%10000==1000&&id>1)settle(t);assert(a.live_count()==l.live_count());max_live=std::max(max_live,int(a.live_count()));}
 // Test a position that survives a quote gap; expiry must not force a close.
 tick(3600000);fill(3600000);tick(4000000);
 assert(a.live_count()==0&&l.live_count()==0);assert(a.actual.resident()>0);settle(4000000);
 tick(4000001);assert(a.actual.resident()==0&&l.live_count()==0);
 std::cout<<"PASS independent actual/profit/loss boundary; max active "<<max_live<<", total anchors "<<id<<", open gap settlement retained\n";
}
