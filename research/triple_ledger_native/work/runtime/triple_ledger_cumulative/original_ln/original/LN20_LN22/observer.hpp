#pragma once
// Independent ledger-native market observer. No original strategy code or rules.
#include <zlib.h>
#include <array>
#include <vector>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <algorithm>
#include <fstream>
#include <stdexcept>
#include <string>
using I=int64_t;
struct Q{I t;int b,a;};
struct Filter{double tau,level=0,vel=0,var=1,act=0,up=0,dn=0,area=0,skew=0;};
struct Band{I period,bar=-1;double o=0,h=0,l=0,ema=0,atr=1,c=0;bool init=false;void push(I t,double p){I n=t/period;if(!init){bar=n;o=h=l=c=ema=p;init=true;return;}if(n!=bar){double tr=std::max(h-l,std::abs(c-ema));atr=.9*atr+.1*tr;ema=.85*ema+.15*c;bar=n;o=h=l=p;}h=std::max(h,p);l=std::min(l,p);c=p;}};
struct Target{I id,ord,t,exit,side;};
struct Forest{struct N{int f,l,r,miss;double v;};std::vector<std::vector<N>> trees;int cls=0;void read(const char*p){std::ifstream f(p);int n;f>>cls>>n;trees.resize(n);for(auto&tr:trees){int k;f>>k;tr.resize(k);for(auto&z:tr)f>>z.f>>z.l>>z.r>>z.miss>>z.v;}if(!f)throw std::runtime_error("model");}void score(const float*x,double*y)const{for(int j=0;j<cls;j++)y[j]=0;for(size_t j=0;j<trees.size();j++){auto&tr=trees[j];int k=0;while(tr[k].f>=0){auto&n=tr[k];float v=x[n.f];k=(std::isnan(v)?n.miss:v<=n.v)?n.l:n.r;}y[j%cls]+=tr[k].v;}if(cls>1){double m=*std::max_element(y,y+cls),s=0;for(int j=0;j<cls;j++)s+=(y[j]=exp(y[j]-m));for(int j=0;j<cls;j++)y[j]/=s;}}};
uint64_t mix(uint64_t x){x^=x>>30;x*=0xbf58476d1ce4e5b9ULL;x^=x>>27;x*=0x94d049bb133111ebULL;return x^(x>>31);}
constexpr int NF=104;
struct Observer{std::array<Filter,8> fs={Filter{125},Filter{500},Filter{2000},Filter{8000},Filter{32000},Filter{128000},Filter{512000},Filter{2048000}};std::array<Band,7> bs={Band{1000},Band{5000},Band{15000},Band{60000},Band{300000},Band{1800000},Band{14400000}};I last=-1;double mid=0,spread=0;int b=0,a=0;void push(Q q){double p=(q.b+q.a)*.5,sp=q.a-q.b;bool reset=last<0||q.t-last>3600000;double dt=reset?0:double(q.t-last),d=reset?0:p-mid,db=reset?0:q.b-b,da=reset?0:q.a-a;if(reset){for(auto&f:fs){double tau=f.tau;f=Filter{tau};f.level=p;}}for(auto&f:fs){double decay=exp(-dt/f.tau),gain=1-exp(-std::max(1.,dt)/f.tau);double res=p-f.level;f.level+=gain*res;f.area=decay*f.area+.5*(f.vel*(da-db)-(f.up-f.dn)*d);f.vel=decay*f.vel+d;f.var=decay*f.var+d*d;f.act=decay*f.act+1;f.up=decay*f.up+std::max(0.,db)+std::max(0.,da);f.dn=decay*f.dn+std::max(0.,-db)+std::max(0.,-da);f.skew=decay*f.skew+(sp-spread)*d;}for(auto&z:bs)z.push(q.t,p);last=q.t;mid=p;spread=sp;b=q.b;a=q.a;}
 void features(float*x,I t,I dt){int j=0;auto put=[&](double v){x[j++]=float(v);};put(spread);put(log1p(dt));put(sin(2*M_PI*(t%60000)/60000.));put(cos(2*M_PI*(t%60000)/60000.));put(sin(2*M_PI*(t%86400000)/86400000.));put(cos(2*M_PI*(t%86400000)/86400000.));for(auto&f:fs){double v=sqrt(1+f.var);put((mid-f.level)/v);put(f.vel/v);put(log1p(f.var));put(log1p(f.act));put((f.up-f.dn)/(1+f.up+f.dn));put(f.area/(1+f.var+f.up+f.dn));put(f.skew/(1+f.var));}for(auto&z:bs){double den=std::max(1.,z.atr);put((mid-z.o)/den);put((2*mid-z.h-z.l)/std::max(1.,z.h-z.l));put((mid-z.ema)/den);put(log1p(z.h-z.l));put(log1p(z.atr));}for(int i=0;i<7;i++)put(fs[i].vel/std::sqrt(1+fs[i].var)-fs[i+1].vel/std::sqrt(1+fs[i+1].var));if(j!=NF)throw std::runtime_error("feature width");}
};
