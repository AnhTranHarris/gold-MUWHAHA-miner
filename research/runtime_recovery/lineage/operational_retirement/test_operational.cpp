#include "dual_ledger.hpp"
#include "max_loss_ledger.hpp"
#include "active_shadow.hpp"
#include <cassert>
#include <iostream>
int main(){
 setenv("TL_OPERATIONAL_REPLAY","1",1);
 hg41::Ledger d;maxloss::Ledger l;d.init(50000);l.init(50000);
 for(int i=0;i<10000;i++){
  int64_t t=1000LL*i;d.quote(i,t,100000+i,100002+i);l.quote(i,t,100000+i,100002+i);
  d.fill(i,i,t,100000+i,100002+i,i%2,1);l.fill(i,i,t,100000+i,100002+i,i%2,1);
  if(i>0&&i!=201){d.settle(i-1,i,t,10);l.settle(i-1,i,t,10);}
  assert(d.resident()<=121&&d.resident()==l.resident());
  assert(d.first_index()==l.first_index()&&d.size()==size_t(i+1));
 }
 assert(d.evicted()==9879&&d.by_id.resident()==121);
 d.quote(10000,10200000,100000,100002);l.quote(10000,10200000,100000,100002);
 assert(d.resident()==0&&l.resident()==0&&d.by_id.resident()==0);
 d.settle(200,10000,10200000,-19);l.settle(200,10000,10200000,-19);
 bool noarchive=false,duplicate=false;
 try{d.audit_row_at(200);}catch(const std::logic_error&){noarchive=true;}
 try{d.settle(200,10000,10200000,-19);}catch(const std::logic_error&){duplicate=true;}
 assert(noarchive&&duplicate);
 for(auto x:d.view(10000,10200000))assert(x==0);
 tl_rolling::Audit<int> report;assert(!report.retaining());
 ActiveShadowRows<int> shadow;
 for(int i=0;i<1000000;i++){
  report.append(i);shadow.push_back(i);
  if(i%2){shadow.mature(i);assert(shadow[i]==i);shadow.settle(i);}
  else{shadow.settle(i);assert(shadow[i]==i);shadow.mature(i);}
  assert(shadow.resident()==0);
 }
 assert(report.size()==1000000&&shadow.peak()==1);
 bool expired=false;try{shadow[0];}catch(const std::out_of_range&){expired=true;}assert(expired);
 std::cout<<"PASS 10000 actual/virtual rows, 1000000 discarded report rows and shadow identities; strict 120s, late settlement once, expired inference inaccessible\n";
}
