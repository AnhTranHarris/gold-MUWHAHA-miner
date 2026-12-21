// Deterministic differential test of chronological delivery against full
// row polling, including same-time ticks, sparse arrivals, gap invalidation,
// delayed fills and 15/30 second witnesses.
#include "chronological_agenda.hpp"
#include <array>
#include <cassert>
#include <random>
#include <iostream>
struct State{int trigger=-1,fill=-1,expiry=-1,h15=-1,h30=-1;bool operator==(const State&o)const{return trigger==o.trigger&&fill==o.fill&&expiry==o.expiry&&h15==o.h15&&h30==o.h30;}};
struct Row{int d;std::array<State,3> s{};};
int main(){
 std::mt19937 rng(5503);std::vector<int64_t> t;std::vector<int> mid,spread;
 std::vector<Row> ref,fast;tl_chrono::Agenda a;
 auto advance=[&](Row&r,int j){if(j<=r.d)return;for(int k=0;k<3;k++){auto&s=r.s[k];if(s.expiry>=0||s.h30>=0)continue;auto dt=t[j]-t[r.d];int lim=k==0?1000:k==1?3000:5000;if(s.trigger<0){if(t[j]-t[j-1]>2000||dt>lim+2000){s.expiry=j;continue;}bool trigger=k<2?dt>=lim:dt<=lim&&(std::abs(mid[j]-mid[r.d])>=std::max(10,spread[r.d])||4*spread[j]<=3*spread[r.d]);if(trigger)s.trigger=j;else if(k==2&&dt>lim){s.expiry=j;continue;}}else if(s.fill<0)s.fill=j;if(s.fill>=0){if(s.h15<0&&t[j]>t[s.fill]+15000)s.h15=j;if(s.h30<0&&t[j]>t[s.fill]+30000)s.h30=j;}}};
 for(int j=0;j<40000;j++){
  int dt=j==0?0:rng()%100==0?3000+rng()%50000:rng()%11==0?0:rng()%300;
  t.push_back((j?t.back():0)+dt);mid.push_back((j?mid.back():400000)+int(rng()%9)-4);spread.push_back(10+rng()%8);
  for(auto&row:ref)advance(row,j);
  for(size_t id:a.ready(t[j],j&&dt>2000)){
   auto&r=fast[id];advance(r,j);int64_t time=tl_chrono::Agenda::never;bool n=false,m=false,g=false;
   for(int k=0;k<3;k++){auto&s=r.s[k];if(s.expiry>=0||s.h30>=0)continue;if(j<=r.d)n=true;else if(s.trigger<0){if(k==2)m=true;else{g=true;time=std::min<int64_t>(time,t[r.d]+(k==0?1000:3000));}}else if(s.fill<0)n=true;else time=std::min<int64_t>(time,t[s.fill]+(s.h15<0?15001:30001));}
   a.schedule(id,time,n,m,g);
  }
  assert(ref.size()==fast.size());for(size_t i=0;i<ref.size();i++)assert(ref[i].s==fast[i].s);
  if(rng()%17==0){a.expect(ref.size());ref.push_back(Row{j});fast.push_back(Row{j});}
 }
 a.report("synthetic_transition");std::cout<<"PASS transition state equivalence on "<<t.size()<<" irregular quotes, "<<ref.size()<<" rows\n";
}
