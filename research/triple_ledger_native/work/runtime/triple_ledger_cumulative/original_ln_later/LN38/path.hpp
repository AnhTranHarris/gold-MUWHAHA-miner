#pragma once
#include "../LN36/profit_engine.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <deque>
// Quote-only pre-entry path geometry. Prices in cents, time in ms.
struct PathState {
 static constexpr int K=6,D=10,N=K*D; static constexpr I hs[K]={250,1000,3000,8000,30000,120000};
 struct Node{Quote q;I ord;double var=0,rv=0,area=0,integral=0,sync=0;};
 struct Win{I ptr=0;std::deque<std::pair<I,int>> lo,hi;};
 std::deque<Node> hist;std::array<Win,K>w;I ord=-1,base=0; Quote origin{};
 void observe(Quote q){++ord;bool reset=hist.empty()||q.t-hist.back().q.t>MAX_GAP; if(!hist.empty()&&q.t<hist.back().q.t)throw std::runtime_error("chronology");if(reset){hist.clear();base=ord;origin=q;for(auto&v:w){v={};v.ptr=ord;}hist.push_back({q,ord});}else{Node p=hist.back(),n=p;n.q=q;n.ord=ord;double db=q.b-p.q.b,da=q.a-p.q.a,dm=.5*(db+da);n.var+=std::abs(dm);n.rv+=dm*dm;n.area+=(p.q.b-origin.b)*da-(p.q.a-origin.a)*db;n.integral+=(.5*(p.q.b+p.q.a-origin.b-origin.a))*(q.t-p.q.t);n.sync+=db*da>0?std::abs(dm):0.;hist.push_back(n);}
  int mid=q.a+q.b;for(int k=0;k<K;++k){auto&v=w[k];while(v.ptr<ord&&at(v.ptr+1).q.t<=q.t-hs[k])++v.ptr;while(!v.lo.empty()&&v.lo.back().second>=mid)v.lo.pop_back();while(!v.hi.empty()&&v.hi.back().second<=mid)v.hi.pop_back();v.lo.emplace_back(ord,mid);v.hi.emplace_back(ord,mid);while(v.lo.front().first<v.ptr)v.lo.pop_front();while(v.hi.front().first<v.ptr)v.hi.pop_front();}while(base<w[K-1].ptr){hist.pop_front();++base;}}
 const Node&at(I i)const{return hist[size_t(i-base)];}
 std::array<float,N> features()const{std::array<float,N>x{};auto&n=hist.back();auto q=n.q;for(int k=0;k<K;++k){auto&v=w[k];auto&p=at(v.ptr);double db=q.b-p.q.b,da=q.a-p.q.a,dm=.5*(db+da),var=n.var-p.var,rv=n.rv-p.rv,range=.5*(v.hi.front().second-v.lo.front().second),dt=q.t-p.q.t;double area=n.area-p.area-(p.q.b-origin.b)*da+(p.q.a-origin.a)*db;double integ=n.integral-p.integral-.5*(p.q.b+p.q.a-origin.b-origin.a)*dt;int j=k*D;x[j]=float(dm/100);x[j+1]=float(dm/(1+var));x[j+2]=float((q.a+q.b-v.lo.front().second)/(1+2*range)*2-1);x[j+3]=float(range/100);x[j+4]=float(std::sqrt(std::max(0.,rv))/100);x[j+5]=float((integ/std::max(1.,dt)-.5*dm)/(1+range));x[j+6]=float(area/(1+var*var));x[j+7]=float((n.sync-p.sync)/(1+var));x[j+8]=float((da-db)/100);x[j+9]=float((ord-v.ptr)/(1.+dt/1000.));}return x;}
};
