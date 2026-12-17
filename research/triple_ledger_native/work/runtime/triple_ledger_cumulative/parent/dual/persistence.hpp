#pragma once
#include <array>
#include <algorithm>
#include <cstdint>
namespace hg49 {
constexpr std::array<int,3> delays={250,500,1000};
// Discrete received quotes, not continuous executable quotes. Reset at a nonpositive mark or gap.
// Floor is minimum observed positive mark since run start. First confirmation is at the observed endpoint.
struct Run {
 int32_t start=-1,floor=0,longest=0,runs=0;
 std::array<int32_t,3> first={-1,-1,-1},best={0,0,0};
 void observe(int32_t age,int32_t cash,bool gap=false){
  if(gap||cash<=0){start=-1;floor=0;return;}
  if(start<0){start=age;floor=cash;++runs;}else floor=std::min(floor,cash);
  int d=age-start;longest=std::max(longest,d);
  for(int i=0;i<3;++i)if(d>=delays[i]){if(first[i]<0)first[i]=age;best[i]=std::max(best[i],floor);}
 }
 std::array<int32_t,8> receipt()const{return {longest,runs,first[0],first[1],first[2],best[0],best[1],best[2]};}
};
struct Executable {
 int64_t request=-1,request_ms=-1;
 std::array<int64_t,4> settle={-1,-1,-1,-1};
 std::array<int32_t,4> cash={0,0,0,0};
 static constexpr std::array<int,4> latency={0,250,1000,2000};
 void observe(int64_t j,int64_t now,int32_t val,bool trigger){
  if(request<0&&trigger){request=j;request_ms=now;}
  if(request<0||j<=request)return;
  for(int i=0;i<4;i++)if(settle[i]<0&&now>=request_ms+latency[i]){settle[i]=j;cash[i]=val;}
 }
 bool known()const{return request<0||std::all_of(settle.begin(),settle.end(),[](int64_t x){return x>=0;});}
 double mean()const{double a=0;for(auto v:cash)a+=v;return a/4.;}
 double worst()const{return *std::min_element(cash.begin(),cash.end());}
};
}
