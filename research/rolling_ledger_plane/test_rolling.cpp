#include "dual_ledger.hpp"
#include "max_loss_ledger.hpp"
#include <cassert>
#include <iostream>
int main(){
 hg41::Ledger d;maxloss::Ledger l;d.init(50000);l.init(50000);
 for(int i=0;i<10000;i++){
  int64_t t=1000LL*i;d.quote(i,t,100000+i,100002+i);l.quote(i,t,100000+i,100002+i);
  d.fill(i,i,t,100000+i,100002+i,i%2,1);l.fill(i,i,t,100000+i,100002+i,i%2,1);
  if(i>0&&i!=201){d.settle(i-1,i,t,10);l.settle(i-1,i,t,10);}
  assert(d.resident()<=121&&d.resident()==l.resident());
  assert(d.first_index()==l.first_index());assert(d.size()==size_t(i+1));
  if(i==120)assert(d.first_index()==0);
  if(i==121){assert(d.first_index()==1);bool blocked=false;try{d.row_at(0);}catch(const std::out_of_range&){blocked=true;}assert(blocked);}
 }
 assert(d.evicted()==9879&&d.by_id.resident()==121);
 assert(d.audit_row_at(0)[8]==10&&l.audit_signed_row(0)[8]==10);
 d.quote(10000,10200000,100000,100002);l.quote(10000,10200000,100000,100002);
 assert(d.resident()==0&&l.resident()==0);
 // Gap settlement updates only reporting sink; retired evidence stays invisible.
 d.settle(200,10000,10200000,-19);l.settle(200,10000,10200000,-19);
 assert(d.audit_row_at(200)[8]==-19&&l.audit_signed_row(200)[8]==-19);
 auto v=d.view(10000,10200000);for(auto x:v)assert(x==0);
 auto cloned=d;assert(cloned.audit_row_at(200)==d.audit_row_at(200));
 std::cout<<"PASS fills=10000 expired="<<d.evicted()<<" max_resident="<<d.peak_resident<<" final_resident="<<d.resident()<<" sparse_ids="<<d.by_id.resident()<<" late_settlement=preserved clone=exact\n";
}
