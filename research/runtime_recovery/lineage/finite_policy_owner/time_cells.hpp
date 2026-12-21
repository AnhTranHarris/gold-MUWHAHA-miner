#pragma once
#include <array>
#include <vector>
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <stdexcept>
namespace tl_finite_policy {
constexpr int64_t horizon=3600000, bucket_ms=5000;
// Compact sufficient statistics. A bucket is a <=5s aggregate, not a quote,
// trade or feature history. Drop the entire crossing bucket (strict horizon).
template<size_t N>struct TimeCell{
 struct Bucket{int64_t key,at;std::array<double,N> v{};};
 std::array<double,N> v{};std::vector<Bucket> bins;size_t first=0;int64_t last=-1;
 static int64_t key(int64_t t){return t/bucket_ms*bucket_ms;}
 void age(int64_t t,double tau){
  if(last>t)throw std::logic_error("finite cell time reversal");
  double e=last<0?1:std::exp(-double(t-last)/tau);for(auto&x:v)x*=e;last=t;
  while(first<bins.size()&&bins[first].key<t-horizon){const auto&b=bins[first++];double k=std::exp(-double(t-b.at)/tau);for(size_t i=0;i<N;i++)v[i]-=k*b.v[i];}
  if(first==bins.size()){bins.clear();first=0;v.fill(0);}
  else if(first>=32&&first*2>=bins.size()){bins.erase(bins.begin(),bins.begin()+first);first=0;}
 }
 void add(int64_t now,int64_t anchor,double tau,const std::array<double,N>&x){
  age(now,tau);auto k=key(anchor);if(k<now-horizon)return;
  if(bins.empty()||bins.back().key!=k){if(!bins.empty()&&bins.back().key>k)throw std::logic_error("finite cell anchor reversal");bins.push_back({k,now,{}});}
  auto&b=bins.back();double e=std::exp(-double(now-b.at)/tau);b.at=now;for(size_t i=0;i<N;i++){v[i]+=x[i];b.v[i]=e*b.v[i]+x[i];}
 }
 size_t resident()const{return bins.size()-first;}
};
}
