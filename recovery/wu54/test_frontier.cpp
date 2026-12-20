#include <algorithm>
#include <array>
#include <cstdint>
#include <climits>
#include <vector>
#include <tuple>
#include <stdexcept>
#include <random>
#include <iostream>
#include <cassert>
struct Q{int64_t t;int32_t b,a;};
#include "lifecycle_frontier.hpp"
struct Clock{int lastj,lastband,laststate,count;};
bool original(std::vector<Clock>&b,const Q*q,int j,int64_t age,int band,int st,int count,bool ex){
 bool ev=false;
 for(auto&c:b)if(c.count<64&&age>=250&&((q[j].t-q[c.lastj].t>=1500)||(q[j].t-q[c.lastj].t>=500&&(band!=c.lastband||st!=c.laststate)))){ev=true;c.lastj=j;c.lastband=band;c.laststate=st;++c.count;}
 if(count<64&&ex)b.push_back({j,band,st,count+1});
 std::sort(b.begin(),b.end(),[](auto&a,auto&b){return std::tie(a.lastj,a.lastband,a.laststate,a.count)<std::tie(b.lastj,b.lastband,b.laststate,b.count);});
 b.erase(std::unique(b.begin(),b.end(),[](auto&a,auto&b){return std::tie(a.lastj,a.lastband,a.laststate,a.count)==std::tie(b.lastj,b.lastband,b.laststate,b.count);}),b.end());return ev;
}

struct Surface{int event,base,minimum,maximum,horizon,trigger;int64_t target;bool nominal;};
using Row=std::array<int,7>;
void step_surface(std::vector<Surface>&a,std::vector<Row>&out,const std::vector<Q>&q,int j,int f,int side,tl54::Range*index,int64_t*due){
 const int64_t now=q[j].t;int v=side?q[f].b-q[j].a-2:q[j].b-q[f].a-2;
 if(due&&now<*due)return;
 if(due)*due=INT64_MAX;
 size_t keep=0;
 for(size_t i=0;i<a.size();i++){
  auto&k=a[i];
  if(!index){k.minimum=std::min(k.minimum,v);k.maximum=std::max(k.maximum,v);}
  if(k.trigger<0&&now>=k.target)k.trigger=j;
  if(k.trigger>=0&&j>k.trigger){
   if(index)tl54::marks(*index,q.data(),f,side,0,k.event,j,k.minimum,k.maximum);
   if(!k.nominal){out.push_back({k.event,k.horizon,0,k.trigger,j,k.minimum-k.base,k.maximum-k.base});k.nominal=true;}
   if(now>=q[k.trigger].t+1000){out.push_back({k.event,k.horizon,1,k.trigger,j,k.minimum-k.base,k.maximum-k.base});continue;}
  }
  if(due)*due=std::min(*due,k.trigger<0?k.target:!k.nominal?q[k.trigger].t:q[k.trigger].t+1000);
  a[keep++]=k;
 }
 a.resize(keep);
}

void step_calendar(std::vector<Surface>&a,std::vector<Row>&out,const std::vector<Q>&q,int j,int f,int side,tl54::Range&index,tl54::SurfaceSchedule&c){
 int64_t now=q[j].t;int v=side?q[f].b-q[j].a-2:q[j].b-q[f].a-2;
 c.prepare(a,q.data(),now);
 for(size_t i:c.ready){
  auto&k=a[i];
  if(k.trigger<0&&now>=k.target)k.trigger=j;
  if(k.trigger>=0&&j>k.trigger&&(!k.nominal||now>=q[k.trigger].t+1000)){
   tl54::marks(index,q.data(),f,side,0,k.event,j,k.minimum,k.maximum);
   if(!k.nominal){out.push_back({k.event,k.horizon,0,k.trigger,j,k.minimum-k.base,k.maximum-k.base});k.nominal=true;}
   if(now>=q[k.trigger].t+1000){out.push_back({k.event,k.horizon,1,k.trigger,j,k.minimum-k.base,k.maximum-k.base});c.complete(i);continue;}
  }
  c.rearm(i,k,q.data());
 }
 c.retire(a,q.data());
}
uint64_t horizon_fixture(std::mt19937&gen){
 uint64_t checked=0;
 for(int trial=0;trial<40;trial++){
  int f=0,side=trial%2;std::vector<Q>q(1000);q[0]={1795536000000LL+trial*86400000LL,450000,450020};
  std::vector<Surface>a,b;tl54::SurfaceSchedule cal;tl54::Range index;
  for(int j=1;j<int(q.size());j++){
   int bid=q[j-1].b+int(gen()%41)-20;
   int64_t dt=gen()%17==0?0:gen()%75;
   if(j%199==0)dt=5000;
   q[j]={q[j-1].t+dt,bid,bid+int(gen()%21)+10};index.add(q.data(),j);
   if(dt>2000||q[j].t-q[f].t>30000){a.clear();b.clear();cal=tl54::SurfaceSchedule{};f=j;continue;}
   std::vector<Row>x,y;step_surface(a,x,q,j,f,side,nullptr,nullptr);step_calendar(b,y,q,j,f,side,index,cal);
   assert(x==y);checked+=x.size();assert(a.size()==cal.live);
   if(gen()%10==0){
    int v=side?q[f].b-q[j].a-2:q[j].b-q[f].a-2;
    int h=0;for(int hz:{0,250,1000,3000,5000,8000,12000}){
      if(q[j].t+hz<=q[f].t+29000){Surface k{j,v,v,v,h,hz==0?j:-1,q[j].t+hz,false};a.push_back(k);b.push_back(k);cal.created(b,q.data());}++h;
    }
   }
   if(j%71==0){
    // Canonical old checkpoint shape: materialize lazy extrema, drop index.
    cal.compact(b);for(auto&k:b)tl54::marks(index,q.data(),f,side,0,k.event,j,k.minimum,k.maximum);
    assert(a.size()==b.size());
    for(size_t i=0;i<a.size();i++)assert(std::tie(a[i].event,a[i].base,a[i].minimum,a[i].maximum,a[i].horizon,a[i].trigger,a[i].target,a[i].nominal)==std::tie(b[i].event,b[i].base,b[i].minimum,b[i].maximum,b[i].horizon,b[i].trigger,b[i].target,b[i].nominal));
    index=tl54::Range{};cal=tl54::SurfaceSchedule{};
   }
  }
 }
 return checked;
}
int main(){
 std::mt19937 gen(54);uint64_t old=0,newn=0;
 for(int trial=0;trial<100;trial++){
  std::vector<Q> q(1000);q[0]={1795536000000LL,450000,450020};
  std::vector<Clock>a,b;
  int nat=0;
  for(int j=1;j<int(q.size());j++){
   q[j]={q[j-1].t+int(gen()%200),q[j-1].b+int(gen()%21)-10,q[j-1].a+int(gen()%21)-10};
   auto age=q[j].t-q[0].t;int band=int(gen()%15)-7,st=gen()%3;bool ex=gen()%3==0;
   bool x=original(a,q.data(),j,age,band,st,nat,ex);
   bool y=tl54::branches(b,q.data(),j,age,band,st,nat,ex);
   assert(x==y);if(gen()%10==0&&nat<64)++nat;old+=a.size();newn+=b.size();
  }
 }
 tl54::Range r;std::vector<Q>q(10000);int checks=0;
 for(int j=0;j<int(q.size());j++){
   int b=450000+int(gen()%5000);q[j]={1795536000000LL+j,b,b+int(gen()%50)};r.add(q.data(),j);
   if(j%3==0){int l=gen()%(j+1);auto got=r.query(q.data(),l,j);tl54::Ext x;for(int i=l;i<=j;i++)x=tl54::merge(x,tl54::point(q[i]));
     assert(std::tie(x.bl,x.bh,x.al,x.ah)==std::tie(got.bl,got.bh,got.al,got.ah));++checks;}
 }
 auto horizons=horizon_fixture(gen);std::cout<<horizons<<" horizon settlement rows exact across gaps and checkpoint resets; ";
 std::cout<<"100000 clock quote transitions exact; branch states "<<old<<" -> "<<newn<<"; "<<checks<<" causal range checks exact, "<<r.indexed<<" indexed, "<<r.fallback<<" fallback\n";
}
