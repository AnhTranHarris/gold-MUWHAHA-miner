#pragma once
#include "../LN36/profit_engine.hpp"
#include <array>
#include <deque>
#include <cmath>
#include <algorithm>
// Causal one-second quote aggregates; not actual transaction volumes or depth.
struct Context39 {
 static constexpr int K=5,D=8,N=K*D; static constexpr I H[K]={30,120,300,900,3600};
 struct Sum {double n=0,mid=0,spread=0,rv=0,net=0,variation=0; Sum operator+(const Sum&o)const{return{n+o.n,mid+o.mid,spread+o.spread,rv+o.rv,net+o.net,variation+o.variation};} Sum operator-(const Sum&o)const{return{n-o.n,mid-o.mid,spread-o.spread,rv-o.rv,net-o.net,variation-o.variation};}};
 struct Bar{I sec=0,id=0;double close=0,lo=0,hi=0;Sum sum{},prefix{};};
 struct Win{I ptr=0;std::deque<std::pair<I,double>> lo,hi;};
 std::deque<Bar> hist;std::array<Win,K>w{};Bar cur{};Sum total{};Quote last{};I seq=0,base=0;bool init=false;
 void reset(Quote q){hist.clear();for(auto&v:w)v={};seq=base=0;total={};cur={};cur.sec=q.t/1000;cur.close=cur.lo=cur.hi=.5*(q.b+q.a);last=q;init=true;}
 void push(){cur.id=seq++;total=total+cur.sum;cur.prefix=total;hist.push_back(cur);for(auto&v:w){while(!v.lo.empty()&&v.lo.back().second>=cur.lo)v.lo.pop_back();while(!v.hi.empty()&&v.hi.back().second<=cur.hi)v.hi.pop_back();v.lo.emplace_back(cur.id,cur.lo);v.hi.emplace_back(cur.id,cur.hi);}}
 void trim(I s){for(int k=0;k<K;++k){auto&v=w[k];while(v.ptr<seq&&hist[size_t(v.ptr-base)].sec<s-H[k]+1)++v.ptr;while(!v.lo.empty()&&v.lo.front().first<v.ptr)v.lo.pop_front();while(!v.hi.empty()&&v.hi.front().first<v.ptr)v.hi.pop_front();} // retain one predecessor for prefix subtraction
  while(base+1<w[K-1].ptr&&!hist.empty()){hist.pop_front();++base;}}
 void observe(Quote q){if(init&&q.t<last.t)throw std::runtime_error("chronology");if(!init||q.t-last.t>300000)reset(q);I s=q.t/1000;double m=.5*(q.a+q.b),d=.5*(q.a+q.b-last.a-last.b);if(q.t-last.t>2000)d=0;
  if(s!=cur.sec){push();cur={};cur.sec=s;cur.close=cur.lo=cur.hi=m;trim(s);}cur.close=m;cur.lo=std::min(cur.lo,m);cur.hi=std::max(cur.hi,m);cur.sum=cur.sum+Sum{1,m,double(q.a-q.b),d*d,d>0?1.:d<0?-1.:0.,std::abs(d)};last=q;}
 std::array<float,N> features()const{std::array<float,N>x{};for(int k=0;k<K;++k){auto&v=w[k];Sum p{};if(v.ptr>base)p=hist[size_t(v.ptr-base-1)].prefix;else if(base>0)throw std::runtime_error("prefix retention"); // base retained predecessor unless first history
   Sum z=total-p+cur.sum;double lo=cur.lo,hi=cur.hi,first=cur.close;I start=cur.sec;if(v.ptr<seq){lo=std::min(lo,v.lo.front().second);hi=std::max(hi,v.hi.front().second);const auto&a=hist[size_t(v.ptr-base)];first=a.close;start=a.sec;}
   double range=hi-lo,mean=z.mid/std::max(1.,z.n),spread=last.a-last.b,scale=range+1.;int j=k*D;x[j]=float((cur.close-first)/scale);x[j+1]=float((2*cur.close-hi-lo)/scale);x[j+2]=float((cur.close-mean)/scale);x[j+3]=float(z.n/(1.+cur.sec-start));x[j+4]=float(std::sqrt(z.rv/std::max(1.,z.n))/100.);x[j+5]=float(z.spread/std::max(1.,z.n)/100.);x[j+6]=float(z.net/std::max(1.,z.n));x[j+7]=float(spread/(1.+range));}
  return x;}
};
