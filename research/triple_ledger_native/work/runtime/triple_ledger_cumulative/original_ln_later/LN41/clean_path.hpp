#pragma once
#include "../LN36/profit_engine.hpp"
#include <array>
#include <algorithm>
#include <cmath>
// Snapshot from a chronological container, ending at the observed decision ordinal.
// No subsequent quote, fill price or outcome is accessible. Cents and ms internally.
struct CleanPath {
 static constexpr int N=76;
 static constexpr I horizons[5]={250,1000,3000,8000,30000};
 template<class Q> static std::array<float,N> features(const Q& q,size_t end,int side,const std::array<int,4>& votes){
  std::array<float,N>x{};const Quote e=q[end];size_t lo=end;while(lo>0&&q[lo].t-q[lo-1].t<=MAX_GAP&&q[lo-1].t>=e.t-30000)--lo;
  for(int k=0;k<5;++k){size_t j=end;while(j>lo&&q[j-1].t>=e.t-horizons[k])--j;double first=(q[j].a+q[j].b)*.5,cur=first,mn=first,mx=first,travel=0,up=0,down=0,sync=0,rv=0,ss=0;I tmin=q[j].t,tmax=q[j].t;int run=0,lastsign=0,revs=0;
   for(size_t i=j+1;i<=end;++i){double db=q[i].b-q[i-1].b,da=q[i].a-q[i-1].a,dm=side*.5*(db+da);cur+=dm;travel+=std::abs(dm);up+=std::max(0.,dm);down+=std::max(0.,-dm);rv+=dm*dm;sync+=db*da>0?dm:0.;ss+=q[i].a-q[i].b;int s=(dm>0)-(dm<0);if(s){if(lastsign&&lastsign!=s)++revs;run=s==lastsign?run+s:s;lastsign=s;}if(cur<mn){mn=cur;tmin=q[i].t;}if(cur>mx){mx=cur;tmax=q[i].t;}}
   double range=mx-mn,dt=std::max(1.,double(e.t-q[j].t));int h=k*14;
   x[h]=float((cur-first)/100);x[h+1]=float((up-down)/(1+travel));x[h+2]=float((2*cur-mx-mn)/(1+range));x[h+3]=float(range/100);x[h+4]=float(std::sqrt(rv)/100);x[h+5]=float((cur-mn)/100);x[h+6]=float((mx-cur)/100);x[h+7]=float((e.t-tmin)/1000.);x[h+8]=float((e.t-tmax)/1000.);x[h+9]=float(sync/(1+travel));x[h+10]=float(run);x[h+11]=float(revs/(1.+end-j));x[h+12]=float(1000.*(end-j)/dt);x[h+13]=float(ss/(100.*std::max<size_t>(1,end-j)));
  }
  x[70]=float(e.a-e.b)/100;for(int j=0;j<4;++j)x[71+j]=float(votes[j]*side);x[75]=float(e.t%86400000)/86400000.f;return x;
 }
};
