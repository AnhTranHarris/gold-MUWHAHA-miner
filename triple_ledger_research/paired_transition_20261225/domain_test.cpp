#include <cstdlib>
#include <utility>
#include <iostream>
#include <tuple>
#include <cassert>
#include "max_loss_ledger.hpp"
using namespace hg41;
static void check_virtual(const Virtual&a,const Virtual&b){
 assert(std::tie(a.id,a.fill,a.ms,a.units,a.bid,a.ask,a.mature,a.mature_ms,a.gap,a.peak,a.exit,a.strict_peak,a.strict_exit,a.covered,a.strict_covered,a.early_mature,a.early_covered,a.early_peak,a.early_exit,a.first_positive)==std::tie(b.id,b.fill,b.ms,b.units,b.bid,b.ask,b.mature,b.mature_ms,b.gap,b.peak,b.exit,b.strict_peak,b.strict_exit,b.covered,b.strict_covered,b.early_mature,b.early_covered,b.early_peak,b.early_exit,b.first_positive));
 for(int h=0;h<2;++h)for(int s=0;s<2;++s){auto&x=a.persistence[h][s];auto&y=b.persistence[h][s];assert(x.receipt()==y.receipt()&&x.start==y.start&&x.floor==y.floor);auto&u=a.executable[h][s];auto&v=b.executable[h][s];assert(std::tie(u.request,u.request_ms,u.settle,u.cash)==std::tie(v.request,v.request_ms,v.settle,v.cash));}
}
static void check(const Ledger&a,const Ledger&b,int j,int64_t t){
 assert(a.last==b.last&&a.last_ms==b.last_ms&&a.quote_count==b.quote_count&&a.size()==b.size()&&a.first_index()==b.first_index()&&a.evicted()==b.evicted()&&a.max_pending==b.max_pending&&a.peak_resident==b.peak_resident&&a.pending==b.pending);
 auto x=a.view(j,t),y=b.view(j,t);assert(x==y);
 auto d=a.direction_view(j,t);auto*z=x.data()+10*20;
 assert((d==Ledger::DirectionView{z[0],z[1],z[2],z[3],z[11],z[12]}));
 for(size_t i=a.first_index();i<a.size();++i){assert(a.row_at(i)==b.row_at(i));check_virtual(a.perfect.at(i),b.perfect.at(i));}
}
int main(){
 setenv("TL_OPERATIONAL_REPLAY","1",1);
 for(int test=0;test<3;++test){
  Ledger p,p0,p2,p20;maxloss::Ledger l,l0,l2,l20;PairVirtualDelivery dp,dl;
  for(auto*x:{&p,&p0,&p2,&p20})x->init(100000);
  for(auto*x:{&l,&l0,&l2,&l20})x->init(100000);
  p.bind_pair_transition(&dp,false);p2.bind_pair_transition(&dp,true);
  l.bind_pair_transition(&dl,false);l2.bind_pair_transition(&dl,true);
  int64_t t=0;int ticks=20000;
  for(int j=0;j<ticks;++j){
   t+=test==0?9+(j%7):test==1?(j%1131==0?2001:45+(j%43)):(j%6133==0?121000:(j%5));
   const int64_t bid=200000+((j*137LL)%647)-((j*73LL)%372),ask=bid+12+(j%11);
   if(j%23==0){p2.detach_prior_paths();l2.detach_prior_paths();}
   dp.begin(j);dl.begin(j);l.quote_cooperative(p,j,t,bid,ask);p0.quote(j,t,bid,ask);l0.quote(j,t,bid,ask);
   l2.quote_cooperative(p2,j,t,bid,ask);p20.quote(j,t,bid,ask);l20.quote(j,t,bid,ask);
   auto fill=[&](auto&a,auto&b,int id,int side){a.fill(id,j,t,bid,ask,side,1+id%3);b.fill(id,j,t,bid,ask,side,1+id%3);};
   if(j%23==0){const int id=j*2;const bool pp=test!=1||j%7!=0,ll=test!=1||j%11!=0;
    if(pp)fill(p,p0,id,j%2);if(ll)fill(l,l0,id,j%2);
    if(pp&&(test!=2||j%3!=0))fill(p2,p20,id,j%2);if(ll&&(test!=2||j%4!=0))fill(l2,l20,id,j%2);
   }
   if(j>=3&&(j-3)%23==0){const int f=j-3,id=f*2,net=((j*31)%500)-250;
    auto settle=[&](auto&a,auto&b){a.settle(id,j,t,net);b.settle(id,j,t,net);};
    bool pp=test!=1||f%7!=0,ll=test!=1||f%11!=0;
    if(pp)settle(p,p0);if(ll)settle(l,l0);
    if(pp&&(test!=2||f%3!=0))settle(p2,p20);if(ll&&(test!=2||f%4!=0))settle(l2,l20);
   }
   check(p,p0,j,t);check(l.learning_book(),l0.learning_book(),j,t);check(p2,p20,j,t);check(l2.learning_book(),l20.learning_book(),j,t);
  }
  std::cout<<"case "<<test<<" exact "<<ticks<<" paired_quotes "<<l.paired_quotes+l2.paired_quotes<<" matched_paths "<<l.paired_paths+l2.paired_paths<<" independent "<<l.independent_paths+l2.independent_paths<<" peer "<<l.paired_peer+l2.paired_peer<<"\n";
 }
 std::cout<<"PASS: 60,000 received transitions; independent asymmetric domains and cross-lane divergence, submillisecond bursts, gaps, clock/count retirement, exact full and sparse views, every persistence/executable field\n";
}
