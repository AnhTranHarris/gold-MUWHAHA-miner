#include "dual_ledger.hpp"
#include "max_loss_ledger.hpp"
#include <cassert>
#include <iostream>
int main(){
 setenv("TL_OPERATIONAL_REPLAY","1",1);
 hg41::Ledger d;maxloss::Ledger l;d.init(10000);l.init(10000);
 for(int i=0;i<10000;i++){
  int64_t now=i*10;d.quote(i,now,100000+i,100002+i);l.quote(i,now,100000+i,100002+i);
  if(i%20==0){d.fill(i,i,now,100000+i,100002+i,0,1);l.fill(i,i,now,100000+i,100002+i,0,1);}
  if(i>1&&i%20==1){d.settle(i-1,i,now,1);l.settle(i-1,i,now,1);}
  assert(d.resident()<=60&&d.resident()==l.resident());
  for(size_t k=d.first_index();k<d.size();++k)assert(i-d.actual[k].fill<1200);
  if(i==1199)assert(d.by_id[0]>=0);
  if(i==1200){assert(d.by_id[0]<0);bool failed=false;try{d.row_at(0);}catch(const std::out_of_range&){failed=true;}assert(failed);
    d.settle(0,i,now,-5);l.settle(0,i,now,-5);bool duplicate=false;try{d.settle(0,i,now,-5);}catch(const std::logic_error&){duplicate=true;}assert(duplicate);}
 }
 d.quote(10000,250000,100000,100002);l.quote(10000,250000,100000,100002);
 assert(d.resident()==0&&l.resident()==0);
 std::cout<<"PASS quotes=10001 resident_peak="<<d.peak_resident<<" count_and_time_expiration=true late_settlement_once=true\n";
}
