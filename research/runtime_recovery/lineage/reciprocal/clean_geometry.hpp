#pragma once
// Clean native redesign RD01. No Python callbacks, historical order IDs, or source-date dispatch.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;
using I=int64_t;
constexpr int F=324,H=24,E=12,O=6;
constexpr double COST=.20; // USD, 0.01 XAUUSD lot, 1 oz; executable bid/ask
constexpr I TTL=120000;
struct Q{I t;int32_t b,a;}; static_assert(sizeof(Q)==16);
struct Tape{int fd;size_t n,bytes;const Q*q;Tape(const char*p){fd=open(p,O_RDONLY);struct stat st{};if(fd<0||fstat(fd,&st)||st.st_size%16||!st.st_size)throw runtime_error(p);bytes=st.st_size;n=bytes/16;q=(const Q*)mmap(nullptr,bytes,PROT_READ,MAP_PRIVATE,fd,0);if(q==MAP_FAILED)throw runtime_error("mmap");}~Tape(){munmap((void*)q,bytes);close(fd);}};
double clip(double x,double a=-8,double b=8){return clamp(x,a,b);}
double mid(Q q){return .5*(q.a+q.b);}
double pnl(int s,Q f,Q q){return .01*(s?f.b-q.a:q.b-f.a)-COST;}
struct Pt{Q q;double tv,rv;};
struct Window{
 I span;int count;I l=0;deque<I> lo,hi;
 Window(I ms=0,int n=0):span(ms),count(n){}
 void clear(I i){l=i;lo.clear();hi.clear();}
};
struct Leg{double top=0,low=0,conf=0,scale=1,depth=0;I start=0,ext=0;int stage=0;bool init=false;
 int update(double p,double c,double h,I t,bool gap){if(gap||!init){top=low=p;conf=c;scale=h;stage=0;init=true;start=ext=t;depth=0;return 0;}if(!stage){top=max(top,p);if(top-p>=h){stage=1;scale=h;low=p;conf=c;start=ext=t;depth=top-low;}return 0;}if(t-start>TTL){stage=0;top=p;return 0;}if(p<low){low=p;conf=c;ext=t;depth=max(depth,top-low);stage=1;}double rec=(p-low)/scale,rc=(c-conf)/scale;int sig=0;if(stage==1&&rec>=.22&&rc>=.12){stage=2;sig=1;}if(stage==2&&rec>=.55&&rc>=.32){stage=3;sig|=2;}if(rec>=1.35){stage=0;top=p;}return sig;}
};
struct SamplePath16{
 I start=-1,end=-1;array<double,17> value{};array<int32_t,17> bid{},ask{};
 template<class Access>void make(I st,I i,Q last,Access get){
  start=st;end=i;auto first=get(st);double bb=first.b,aa=first.a,prevB=bb,prevA=aa,rvb=0,rva=0,cross=0,area=0,lagba=0,lagab=0,lastb=0,lasta=0,loB=bb,hiB=bb,loA=aa,hiA=aa,spSum=0,turn=0;
  bid[0]=first.b;ask[0]=first.a;int ilB=0,ihB=0,ilA=0,ihA=0,sign=0;
  for(int j=1;j<=16;j++){auto z=get(st+(i-st)*j/16);bid[j]=z.b;ask[j]=z.a;double b=z.b,a=z.a,db=b-prevB,da=a-prevA;
   rvb+=db*db;rva+=da*da;cross+=db*da;area+=(prevB-bb)*da-(prevA-aa)*db;lagba+=lastb*da;lagab+=lasta*db;lastb=db;lasta=da;prevB=b;prevA=a;
   if(b<loB){loB=b;ilB=j;}if(b>hiB){hiB=b;ihB=j;}if(a<loA){loA=a;ilA=j;}if(a>hiA){hiA=a;ihA=j;}
   spSum+=a-b;int ns=(db+da>0)-(db+da<0);if(ns){turn+=(sign!=0&&ns!=sign);sign=ns;}
  }
  double sp=last.a-last.b,scale=1+sp+sqrt(rvb+rva),denom=1+rvb+rva;
  value={(last.b-bb)/scale,(last.a-aa)/scale,log1p(hiB-loB),log1p(hiA-loA),(last.b-loB)/(1+hiB-loB),(hiA-last.a)/(1+hiA-loA),(ihB-ilB)/16.,(ihA-ilA)/16.,area/denom,(lagba-lagab)/denom,cross/denom,log1p(rvb+rva),(sp-spSum/16)/(1+spSum/16),turn/16.,log1p(double(last.t-first.t)),log1p(double(i-st)),(rvb-rva)/denom};
 }
};
struct Market {
 // Shared bounded quote geometry; count windows are also capped at 120s.
 deque<Pt> ring; I base=0,i=-1; array<Window,12>w={Window(250),Window(1000),Window(2000),Window(5000),Window(10000),Window(15000),Window(30000),Window(120000),Window(120000,8),Window(120000,32),Window(120000,128),Window(120000,512)};
 Q prev{};double tv=0,rv=0,es=0,spr=0,em=0,ea=0,eb[3]{},eask[3]{},v[3]{},b14[3]{},a14[3]{},v14[3]{},slow[4]{},slowvol[4]{};Leg legs[2][3];int arm[2]{};double rec[2]{},flow[2]{};
 I start=0,last11=-TTL,last13[2]={-TTL,-TTL},last14[2]={-TTL,-TTL},lastmove=-TTL,lastperiod=-TTL;int since=0,events=0;
 const Pt& at(I j)const{return ring[size_t(j-base)];}
 double lo(int k)const{return at(w[k].lo.front()).q.a;} double hi(int k)const{return at(w[k].hi.front()).q.b;}
 void advance(Q q){
  ++i;bool first=i==0;I dt=first?0:q.t-prev.t;if(!first&&dt<0)throw runtime_error("nonmonotonic tape");if(q.a<q.b)throw runtime_error("crossed quote");bool gap=first||dt>2000;bool reset=first||dt>TTL;
  if(reset){ring.clear();base=i;tv=rv=0;for(auto&z:w)z.clear(i);start=q.t;es=spr=q.a-q.b;em=ea=0;fill_n(eb,3,0);fill_n(eask,3,0);fill_n(v,3,0);fill_n(b14,3,0);fill_n(a14,3,0);fill_n(v14,3,0);fill_n(arm,2,0);fill_n(rec,2,0);fill_n(flow,2,0);fill_n(slow,4,0);fill_n(slowvol,4,0);}
  double db=reset?0:q.b-prev.b,da=reset?0:q.a-prev.a,dm=.5*(db+da),sp=q.a-q.b;
  tv+=abs(dm);rv+=dm*dm;ring.push_back({q,tv,rv});
  for(auto&z:w){
    while(z.l<i&&(at(z.l).q.t<q.t-z.span||(z.count&&z.l<i-z.count)))++z.l;
    while(!z.lo.empty()&&z.lo.front()<z.l)z.lo.pop_front();while(!z.hi.empty()&&z.hi.front()<z.l)z.hi.pop_front();
    while(!z.lo.empty()&&at(z.lo.back()).q.a>=q.a)z.lo.pop_back();while(!z.hi.empty()&&at(z.hi.back()).q.b<=q.b)z.hi.pop_back();
    z.lo.push_back(i);z.hi.push_back(i);
  }
  while(base<w[7].l){ring.pop_front();++base;}
  // Rational time decay avoids repeated exp calls; original source EMA coefficients retained by family.
  double alpha=double(max<I>(1,dt))/(3000.+max<I>(1,dt));es+=alpha*(sp-es);ea+=.025*(abs(dm)-ea);em+=.025*(dm-em);spr+=.02*(sp-spr);
  constexpr double al[]={.25,.0625,.015625},al14[]={.2,.04,.008};
  for(int k=0;k<3;k++){eb[k]+=al[k]*(db-eb[k]);eask[k]+=al[k]*(da-eask[k]);v[k]+=al[k]*(.5*(abs(db)+abs(da))-v[k]);b14[k]+=al14[k]*(db-b14[k]);a14[k]+=al14[k]*(da-a14[k]);v14[k]+=al14[k]*(.5*(abs(db)+abs(da))-v14[k]);}
  // Long-horizon market statistics, not stored trade or quote histories.
  constexpr double tau[]={180000,900000,3600000,14400000};for(int k=0;k<4;k++){double a=double(max<I>(1,dt))/(tau[k]+max<I>(1,dt));slow[k]=(1-a)*slow[k]+(gap?0:dm);slowvol[k]=(1-a)*slowvol[k]+(gap?0:abs(dm));}
  events=0;since=gap?0:since+1;
  if(since>=16&&q.t-last11>=10000&&q.t-at(w[4].l).q.t>=8000&&sp<=1.5*es+2){
   double d=1+max(0.,hi(4)-lo(4))+sp;
   if((q.a-lo(4)<=.12*d&&dm<0)||(hi(4)-q.b<=.12*d&&dm>0))events|=1;
   if((dm>0&&q.a-lo(2)<.28*d&&db>0)||(dm<0&&hi(2)-q.b<.28*d&&da<0))events|=2;
   if(events)last11=q.t;
  }
  double d=1+spr+4*v[1],r[]={ (q.a-lo(9))/d,(hi(9)-q.b)/d},fl[]={ (eb[0]-.6*eb[1]+.4*eask[0])/d,(-eask[0]+.6*eask[1]-.4*eb[0])/d};
  for(int s=0;s<2;s++){
    double adverse=s?eask[1]:-eb[1],confirm=s?-da:db,acquire=s?db:-da;
    if(gap)arm[s]=0;if(adverse>.13*d&&r[s]<.8)arm[s]=1;
    bool reversal=arm[s]&&r[s]>.35&&rec[s]<=.35&&confirm>0;
    bool catchup=fl[s]>.12&&flow[s]<=.12&&confirm>0&&acquire>=0&&sp<=spr;
    bool breakout=fl[s]>.10&&confirm>0&&(s?q.a<lo(8)+d*.4:q.b>hi(8)-d*.4)&&r[s]>1.2&&flow[s]<=.10;
    if(reversal)arm[s]=0;
    if(i-base>=512&&q.t-at(w[9].l).q.t<=30000&&q.t-last13[s]>=12000&&!gap&&sp<=1.6*spr+3){int z=(reversal?1:0)|(catchup?2:0)|(breakout?4:0);if(z){events|=z<<(2+3*s);last13[s]=q.t;}}
    rec[s]=r[s];flow[s]=fl[s];int z=0;
    for(int k=0;k<3;k++){double h=max(4.,(1+spr+5*v14[1])*(.55+1.05*k));int sig=legs[s][k].update(s?-q.b:q.a,s?-q.a:q.b,h,q.t,gap);if(sig&1)z|=1<<k;if(sig&2)z|=1<<(k+3);}
    if(z&&since>=32&&q.t-last14[s]>=6000&&sp<2*spr+4){events|=z<<(8+6*s);last14[s]=q.t;}
  }
  // Parent-style periodic / short movement source; date-independent, unified once per quote.
  if(since>=16&&q.t-start>=30000){if(q.t-lastperiod>=30000){events|=1<<20;lastperiod=q.t;}if(q.t-lastmove>=6000&&abs(mid(q)-mid(at(w[5].l).q))>=100&&sp<=2*es+4){events|=1<<21;lastmove=q.t;}}
  if(gap||q.t-start<30000)events=0;prev=q;
 }
 array<float,F> features(array<SamplePath16,8>*shared=nullptr)const{
  array<float,F>x{};int p=0;auto put=[&](double z){if(p>=F)throw runtime_error("feature capacity");x[p++]=float(clip(z));};Q q=prev;double sp=q.a-q.b;put(1);
  for(int k=0;k<12;k++){const auto&z=w[k];double l=lo(k),h=hi(k),range=max(0.,h-l),d=1+range+sp;const auto&o=at(z.l);
   put((q.a-l)/d);put((h-q.b)/d);put((mid(q)-mid(o.q))/(1+tv-o.tv+sp));put((mid(q)-mid(o.q))/(1+sqrt(max(0.,rv-o.rv))+sp));put(log1p(range)/7);put(log1p(max(0.,tv-o.tv))/8);
  }
  for(int k=0;k<3;k++){put(eb[k]/(1+v[k]));put(eask[k]/(1+v[k]));put(log1p(v[k])/5);put(b14[k]/(1+v14[k]));put(a14[k]/(1+v14[k]));}
  for(int s=0;s<2;s++)for(int k=0;k<3;k++){const auto&z=legs[s][k];put(z.stage/3.);put(z.depth/max(1.,z.scale));put(((s?-q.b:q.a)-z.low)/z.scale);put(((s?-q.a:q.b)-z.conf)/z.scale);}
  for(int k=0;k<4;k++){put(slow[k]/(1+slowvol[k]));put(log1p(slowvol[k])/10);}
  put(log1p(sp)/6);put((sp-es)/(1+es));put(em/(1+ea));put(rec[0]);put(rec[1]);put(flow[0]);put(flow[1]);double angle=6.283185307179586*(q.t%86400000)/86400000.;put(sin(angle));put(cos(angle)); put(bool(events&3));put(bool(events&28));put(bool(events&224));put(bool(events&(63<<8)));put(bool(events&(63<<14)));put(bool(events&(1<<20)));put(bool(events&(1<<21)));
  // Multi-scale nonlinear interaction basis, interpretable and shared; independent expert weights.
  // Market efficiency / displacement crossed with spread, range, regime flow and side-formation.
  for(int k:{0,2,4,5,6,7,9,11}){
    double a=x[1+6*k+2],b=x[1+6*k+3],h=x[1+6*k+4];
    put(a*a);put(a*h);put(a*x[121]);put(b*x[119]);put(b*x[126]);put(b*x[125]);
  }
  // Inherited V16 signed bid/ask path geometry: the original 16-node
  // path quadrature at eight count/time scales, limited by the shared 120s ring.
  put(log1p(max(0.,sp))/3);put(log1p(double(i>base?q.t-at(i-1).q.t:0))/3);put(sin(angle));put(cos(angle));
  for(int k=0;k<8;k++){
    I st=k<4?max<I>(base,i-(I(8)<<(2*k))):w[array<int,4>{1,3,6,7}[k-4]].l;
    SamplePath16 local;auto& path=shared?(*shared)[k]:local;
    path.make(st,i,q,[&](I idx){return at(idx).q;});
    for(int c=0;c<17;c++){double v=path.value[c];if(c==2||c==3||c==11||c==14||c==15)v/=3.;put(v);}
  }
  if(p!=F)throw runtime_error("feature count");
  return x;
 }
};
