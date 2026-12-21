#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
namespace tl_market {
constexpr int64_t horizon=3600000, span=60000;
inline int64_t key(int64_t t){return t/span*span;}
// Sufficient-statistic buckets, not raw quotes. Count decay is lazy per
// bucket; only an actual event advances the respective specialist clock.
template<size_t N>struct Count {
 struct B{int64_t t;uint64_t seq;std::array<double,N> v{};};
 std::array<double,N> v{};std::vector<B> b;size_t first=0;uint64_t seq=0;
 void expire(int64_t now,double rate){
  while(first<b.size()&&b[first].t<now-horizon){auto&x=b[first++];double a=std::pow(rate,double(seq-x.seq));for(size_t i=0;i<N;i++)v[i]-=a*x.v[i];}
  if(first==b.size()){b.clear();first=0;v.fill(0);seq=0;}
  else if(first>=8&&first*2>=b.size()){b.erase(b.begin(),b.begin()+first);first=0;}
 }
 void add(int64_t now,int64_t anchor,double rate,const std::array<double,N>&x){
  expire(now,rate);auto t=key(anchor);if(t<now-horizon)return;
  ++seq;for(auto&z:v)z*=rate;
  // Maturities can arrive in a different order; only up to two minute
  // buckets can overlap in the V20 passage clocks.
  auto it=!b.empty()&&b.back().t==t?b.end()-1:(!b.empty()&&b.back().t<t?b.end():std::lower_bound(b.begin()+first,b.end(),t,[](const B&u,int64_t k){return u.t<k;}));
  if(it==b.end()||it->t!=t)it=b.insert(it,B{t,seq,{}});
  uint64_t elapsed=seq-it->seq;double a=elapsed==0?1.:elapsed==1?rate:std::pow(rate,double(elapsed));it->seq=seq;
  for(size_t i=0;i<N;i++){v[i]+=x[i];it->v[i]=a*it->v[i]+x[i];}
 }
};
template<size_t N>struct Halving{
 struct B{int64_t t;uint64_t epoch;std::array<double,N> v{};};
 std::array<double,N> v{};std::vector<B>b;size_t first=0;uint64_t epoch=0;
 static double weight(uint64_t d){return d>1074?0:std::ldexp(1.,-int(d));}
 void expire(int64_t now){
  while(first<b.size()&&b[first].t<now-horizon){auto&x=b[first++];double a=weight(epoch-x.epoch);for(size_t i=0;i<N;i++)v[i]-=a*x.v[i];}
  if(first==b.size()){b.clear();first=0;v.fill(0);epoch=0;}
  else if(first>=8&&first*2>=b.size()){b.erase(b.begin(),b.begin()+first);first=0;}
 }
 void add(int64_t now,int k,int j,int db,int da){
  expire(now);auto t=key(now);if(b.empty()||b.back().t!=t)b.push_back({t,epoch,{}});
  auto&x=b.back();if(x.epoch!=epoch){double a=weight(epoch-x.epoch);for(auto&z:x.v)z*=a;x.epoch=epoch;}
  auto inc=[&](int i,double a){v[i]+=a;x.v[i]+=a;};
  inc(k,1);inc(18+j,db);inc(24+j,da);inc(30+j,1);inc(36,1);
  if(v[36]>20000){++epoch;for(auto&z:v)z*=.5;}
 }
};
}
