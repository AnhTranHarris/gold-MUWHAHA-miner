#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using I=int64_t; struct Q{I t;int32_t b,a;};
constexpr std::array<I,11> H{125,250,500,1000,2000,5000,15000,30000,45000,60000,300000};
#include "structural.hpp"
constexpr int BASE=11*13+12;
constexpr int F=BASE+101; // 155: no absolute price, date, phase, target or parent signal
struct Sum{double v=0,sq=0,bd=0,ad=0,sp=0,spchg=0,tm=0,tm2=0,dt=0,sign=0;};
struct Win{size_t j=0;std::deque<size_t> hi,lo;};
int main(int argc,char**argv){try{if(argc!=3)return 2;std::ifstream in(argv[1],std::ios::binary|std::ios::ate);size_t sz=in.tellg();if(!in||sz%sizeof(Q))return 3;in.seekg(0);std::vector<Q>q(sz/sizeof(Q));in.read((char*)q.data(),sz);if(!in||q.empty())return 4;FILE* ids=fopen(argv[2],"rb");if(!ids)return 5;setvbuf(stdout,nullptr,_IOFBF,1<<20);uint32_t wanted=0;bool has=fread(&wanted,4,1,ids)==1;std::vector<Sum> p(q.size()+1);std::array<Win,H.size()> w;StructBank sb;size_t start=0,emitted=0;double base=(double(q[0].b)+q[0].a)*.5;
 auto mid=[&](size_t i){return (double(q[i].b)+q[i].a)*.5-base;};
 for(size_t i=0;i<q.size()&&has;i++){
  if(i&&q[i].t<q[i-1].t)throw std::runtime_error("order");
  if(q[i].b<=0||q[i].a<q[i].b)throw std::runtime_error("quote");
  if(i&&q[i].t-q[i-1].t>300000){start=i;for(auto&z:w){z.j=i;z.hi.clear();z.lo.clear();}}
  double m=mid(i),spread=q[i].a-q[i].b,dt=i>start?double(q[i].t-q[i-1].t):0,d=i>start?m-mid(i-1):0,db=i>start?q[i].b-q[i-1].b:0,da=i>start?q[i].a-q[i-1].a:0,ds=i>start?spread-(q[i-1].a-q[i-1].b):0;
  p[i+1]=p[i];auto&v=p[i+1];v.v+=std::abs(d);v.sq+=d*d;v.bd+=std::abs(db);v.ad+=std::abs(da);v.sp+=spread;v.spchg+=std::abs(ds);v.tm+=(i>start?mid(i-1):m)*dt;v.tm2+=(i>start?mid(i-1)*mid(i-1):m*m)*dt;v.dt+=dt;v.sign+=(d>0)-(d<0);
  // All windows evolve using observed quotes only. Update extrema per quote; elapsed-time windows are not candle-aligned.
  for(size_t k=0;k<H.size();k++){auto&z=w[k];auto t=q[i].t-H[k];while(z.j<i&&q[z.j+1].t<=t)z.j++;while(!z.hi.empty()&&q[z.hi.front()].t<t)z.hi.pop_front();while(!z.lo.empty()&&q[z.lo.front()].t<t)z.lo.pop_front();while(!z.hi.empty()&&mid(z.hi.back())<=m)z.hi.pop_back();while(!z.lo.empty()&&mid(z.lo.back())>=m)z.lo.pop_back();z.hi.push_back(i);z.lo.push_back(i);}
  sb.update(q[i]);
  if(i!=wanted)continue;
  std::array<float,F>x{};int j=0;auto add=[&](double a){x[j++]=float(std::clamp(a,-100000.,100000.));};
  add(std::log1p(spread));add(std::log1p(dt));add(d/(1+spread));add(db/(1+spread));add(da/(1+spread));add(ds/(1+spread));
  for(int n:{1,2,4,8,16,32}){size_t z=i>start+size_t(n)?i-n:start;add((m-mid(z))/(1+spread+std::sqrt(std::max(0.,p[i+1].sq-p[z+1].sq))));}
  for(size_t k=0;k<H.size();k++){auto&z=w[k];size_t a=z.j;auto&u=p[a+1];double vol=std::max(0.,v.sq-u.sq),scale=std::sqrt(1+vol),ret=m-mid(a),activity=v.v-u.v,hi=std::max(mid(a),mid(z.hi.front())),lo=std::min(mid(a),mid(z.lo.front())),rng=hi-lo,n=double(i-a+1),span=std::max(1.,v.dt-u.dt);double avg=(v.tm-u.tm)/span,vr=std::max(0.,(v.tm2-u.tm2)/span-avg*avg);if(i==a){avg=m;vr=0;}
  add(ret/scale);add(ret/(1+activity));add(std::log1p(vol));add(std::log1p(rng));add((2*m-hi-lo)/(1+rng));add((m-avg)/std::sqrt(1+vr));add(std::log1p(n));add((v.sign-u.sign)/n);add((v.bd-u.bd-v.ad+u.ad)/(1+v.bd-u.bd+v.ad-u.ad));add((spread-(v.sp-u.sp)/std::max(1.,n-1))/(1+spread));add(std::log1p(std::max(0.,v.spchg-u.spchg)));add(std::log1p(double(q[i].t-q[z.hi.front()].t)));add(std::log1p(double(q[i].t-q[z.lo.front()].t)));}
  if(j!=BASE)throw std::runtime_error("width");
  sb.feat(x.data()+BASE);
  for(float f:x)if(!std::isfinite(f))throw std::runtime_error("finite");
  if(fwrite(x.data(),4,F,stdout)!=F)throw std::runtime_error("write");
  emitted++;uint32_t prev=wanted;has=fread(&wanted,4,1,ids)==1;if(has&&wanted<=prev)throw std::runtime_error("ids order");
 }
 if(has)throw std::runtime_error("candidate missing");
 fclose(ids);std::cerr<<"emitted="<<emitted<<" rows="<<q.size()<<"\n";return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
