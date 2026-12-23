#pragma once
#include <array>
#include <vector>
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <stdexcept>
// A route clock stores weighted sufficient statistics, not historical offers.
// Exact inherited elapsed-time recurrence until evidence expiry. Each clock
// has its own capped logarithmic advance and is independently normalized.
// Speculation is an O(1) scalar/back-bucket checkpoint, not a deep history copy.
namespace tl_route_roll {
constexpr int64_t horizon=3600000, bucket=5000;
struct Clock {
 struct B {int64_t t;double at,sum,mass;};
 double sum=0,mass=0,at=0;
 int64_t last=-1;size_t first=0;
 std::vector<B> bins;
 struct Snap {double sum,mass,at;int64_t last;size_t first,n;B tail;};
 Snap checkpoint()const{return {sum,mass,at,last,first,bins.size(),bins.empty()?B{}:bins.back()};}
 void rollback(const Snap&s){sum=s.sum;mass=s.mass;at=s.at;last=s.last;first=s.first;bins.resize(s.n);if(s.n)bins.back()=s.tail;}
 void expire(int64_t t){
  if(last>t)throw std::logic_error("rolling route chronology");
  while(first<bins.size()&&bins[first].t<t-horizon){const auto&b=bins[first++];double e=std::exp(b.at-at);sum-=e*b.sum;mass-=e*b.mass;}
  if(first==bins.size()){sum=mass=0;}
 }
 bool ready()const{return mass>1e-14;}
 double get()const{return ready()?sum/mass:0.;}
 void push(int64_t t,double x,double tau,double cap=INFINITY){
  expire(t);auto k=t/bucket*bucket;bool seeded=ready();
  double logstep=last<0?0:std::min(cap,double(t-last)/tau);
  double e=seeded?std::exp(-logstep):0.;at+=logstep;last=t;
  double a=1-e;
  // Keep previous bucket available for undo even after expiry.
  if(first==bins.size()||bins.back().t!=k)bins.push_back({k,at,0,0});
  auto&b=bins.back();double decay=std::exp(b.at-at);
  b.sum=decay*b.sum+a*x;b.mass=decay*b.mass+a;b.at=at;
  sum=e*sum+a*x;mass=e*mass+a;
 }
 void compact(){if(first==bins.size()){bins.clear();first=0;}else if(first>=16&&first*2>=bins.size()){bins.erase(bins.begin(),bins.begin()+first);first=0;}}
};
}
