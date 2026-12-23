#pragma once
#include <array>
#include <deque>
#include <cstdint>
#include <stdexcept>
// One unresolved source identity, six independent first-passage authorities.
// Common spread-adjusted BUY/SELL movement and actual gap calculated once;
// original per-horizon inclusivity, label duration and event order retained.
namespace tl_passage {
struct Trial {
 int origin,record,c,f,bid,ask;int64_t t;
 uint8_t active=7;bool gap=false;
 std::array<int8_t,6> y{};
 std::array<float,6> duration{1,1,1,1,1,1};
};
struct Owner {
 std::deque<Trial> trials;
 uint64_t issued=0,visits=0,independent_visits=0,matured=0,peak=0;
 void clear(){trials.clear();}
 void issue(int d,int id,int c,int f,int64_t t,int bid,int ask){
  if(!trials.empty()&&d<=trials.back().origin)throw std::logic_error("passage source chronology");
  trials.push_back({d,id,c,f,bid,ask,t});++issued;if(peak<trials.size())peak=trials.size();
 }
 template<class F>void advance(int d,int64_t t,int bid,int ask,bool gap,F&&mature){
  for(auto&v:trials){
   if(!v.active)continue;++visits;v.gap|=gap;
   int64_t age=t-v.t;int n=d-v.origin;
   int buy=bid-v.ask-2,sell=v.bid-ask-2;
   for(int k=0;k<3;k++)if(v.active&(1<<k)){
    independent_visits+=2;
    int ev=k==0?4:k==1?12:48,ms=k==0?250:k==1?1000:3000;
    if(age<=ms)for(int s=0;s<2;s++){int i=2*k+s,margin=s*20;if(!v.y[i]){int y=buy>margin?1:sell>margin?2:0;if(y){v.y[i]=y;v.duration[i]=float(age)/ms;}}}
    if(n>=ev||age>=ms){for(int s=0;s<2;s++){int i=2*k+s;mature(i,v.record,v.c,v.f,v.gap?-1:v.y[i],v.duration[i],v.t);++matured;}v.active&=uint8_t(~(1<<k));}
   }
  }
  while(!trials.empty()&&!trials.front().active)trials.pop_front();
 }
};
}
