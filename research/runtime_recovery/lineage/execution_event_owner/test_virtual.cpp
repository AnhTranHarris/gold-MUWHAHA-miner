#include "dual_ledger.hpp"
#include "max_loss_ledger.hpp"
#include <iostream>
#include <random>
#include <cstring>
template<class L>auto row(const L&l,size_t i){if constexpr(std::is_same_v<L,hg41::Ledger>)return l.audit_row_at(i);else return l.audit_signed_row(i);}
template<class L>void check(const L&a,const L&b,int j,int64_t t){
 if(a.size()!=b.size()||a.resident()!=b.resident()||a.first_index()!=b.first_index()||a.view(j,t)!=b.view(j,t))throw std::logic_error("virtual or economic view changed");
 for(size_t k=a.first_index();k<a.size();k++){
  if(row(a,k)!=row(b,k))throw std::logic_error("virtual row changed");
  auto x=a.audit_virtual_at(k),y=b.audit_virtual_at(k);
  for(int h=0;h<2;h++)for(int s=0;s<2;s++){
   if(x.persistence[h][s].receipt()!=y.persistence[h][s].receipt()||x.executable[h][s].settle!=y.executable[h][s].settle||x.executable[h][s].cash!=y.executable[h][s].cash||x.executable[h][s].request!=y.executable[h][s].request||x.executable[h][s].request_ms!=y.executable[h][s].request_ms)throw std::logic_error("virtual persistence or execution changed");
  }
 }
}
int main(){
 hg41::Ledger p[4];maxloss::Ledger l[4];hg41::PairVirtualDelivery profit,loss;
 for(auto&v:p)v.init(20000);for(auto&v:l)v.init(20000);
 p[0].bind_pair_transition(&profit,false);p[1].bind_pair_transition(&profit,true);l[0].bind_pair_transition(&loss,false);l[1].bind_pair_transition(&loss,true);
 std::mt19937 rng(28811);int64_t t=0;int price=200000;uint64_t checks=0;
 struct Fill{int id,j;bool lanes[2];};std::deque<Fill>open;
 for(int j=0;j<20000;j++){
  t+=rng()%420;if(j%977==0)t+=2200;if(j%4003==0)t+=122000;price+=int(rng()%51)-25;int ask=price+13;
  profit.begin(j);loss.begin(j);
  // Before the second quote, its private previous frontier has not changed.
  p[0].quote(j,t,price,ask);l[0].quote(j,t,price,ask);
  p[1].quote(j,t,price,ask);l[1].quote(j,t,price,ask);
  for(int i=2;i<4;i++){p[i].quote(j,t,price,ask);l[i].quote(j,t,price,ask);}
  if(j%17==2){Fill f{j,j,{true,j%119!=2}};open.push_back(f);for(int i=0;i<4;i++){int lane=i%2;if(!f.lanes[lane])continue;int units=(lane&&j%51==2)?2:1;p[i].fill(j,j,t,price,ask,j%2,units);l[i].fill(j,j,t,price,ask,j%2,units);}}
  while(!open.empty()&&j-open.front().j>=7){auto f=open.front();open.pop_front();for(int i=0;i<4;i++){int lane=i%2;if(!f.lanes[lane])continue;int net=30-lane*(f.j%3);p[i].settle(f.id,j,t,net);l[i].settle(f.id,j,t,net);}}
  if(j%19==0){check(p[0],p[2],j,t);check(p[1],p[3],j,t);check(l[0],l[2],j,t);check(l[1],l[3],j,t);++checks;}
 }
 for(int i=0;i<2;i++)for(size_t k=0;k<p[i].size();k++){if(row(p[i],k)!=row(p[i+2],k)||row(l[i],k)!=row(l[i+2],k))return 1;}
 std::cout<<"checks="<<checks<<" profit_shared="<<profit.reused<<" profit_independent="<<profit.branches<<" loss_shared="<<loss.reused<<" loss_independent="<<loss.branches<<" mismatch=0\n";
 return !(profit.reused&&profit.branches&&loss.reused&&loss.branches);
}
