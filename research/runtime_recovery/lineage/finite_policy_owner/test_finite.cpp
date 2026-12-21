#include "time_cells.hpp"
#include "finite_market.hpp"
#include <cassert>
#include <iostream>
#include <random>
#include <deque>
#include <tuple>
using namespace std;
void eq(double a,double b){assert(abs(a-b)<1e-7*(1+abs(b)));}
int main(){
 mt19937 rng(721); int64_t t=7200000; double rate=.995,tau=1800000;
 tl_market::Count<2> c;tl_finite_policy::TimeCell<2> tc;
 struct Event{int64_t t,anchor;double z;uint64_t i;};
 deque<Event> e;deque<Event> f;int checks=0;
 for(uint64_t i=0;i<40000;i++){
  t+=rng()%1000;if(i%2222==0)t+=600000;int64_t anchor=t-(rng()%3000);
  double z=int(rng()%100)-50;c.add(t,anchor,rate,{1.,z});e.push_back({t,anchor,z,i});tc.add(t,t,tau,{1.,z});f.push_back({t,t,z,i});
  if(i%137==0){
   double n=0,v=0;for(auto &x:e)if(tl_market::key(x.anchor)>=t-tl_market::horizon){double w=pow(rate,double(i-x.i));n+=w;v+=w*x.z;}
   eq(c.v[0],n);eq(c.v[1],v);
   n=v=0;for(auto&x:f)if(tl_finite_policy::TimeCell<2>::key(x.anchor)>=t-tl_finite_policy::horizon){double w=exp(-double(t-x.t)/tau);n+=w;v+=w*x.z;}
   eq(tc.v[0],n);eq(tc.v[1],v);checks+=4;
  }
  while(!e.empty()&&e.front().t<t-3610000)e.pop_front();while(!f.empty()&&f.front().t<t-3610000)f.pop_front();
 }
 c.expire(t+3600001,rate);tc.age(t+3600001,tau);assert(c.v[0]==0&&c.v[1]==0&&tc.resident()==0&&tc.v[0]==0&&tc.v[1]==0);
 tl_market::Halving<37> h;double n=0,b=0,a=0;int64_t now=7200000;
 for(int i=0;i<50000;i++){now+=10;h.add(now,3,1,i%10,-(i%11));n++;b+=i%10;a-=i%11;if(n>20000){n*=.5;b*=.5;a*=.5;}eq(h.v[36],n);eq(h.v[19],b);eq(h.v[25],a);checks+=3;}
 h.expire(now+3600001);for(double v:h.v)assert(!v);
 cout<<"PASS finite count/time decay, 60s/5s bucket expiration, V21 halving: "<<checks<<" moment checks; strict expiry after long gap\n";
}
