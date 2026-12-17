#pragma once
#include "profit_engine.hpp"
#include <array>
#include <cmath>
#include <algorithm>
// Causal directional-change state. All prices in cents, elapsed time in ms.
struct Impulse {
 static constexpr int N=36; Quote last{}; bool init=false; double vol=10.;
 struct Leg {int dir=0; double origin=0,ext=0,travel=0,sync=0; I begin=0,peak=0; double prev=0; I prevdur=0; int reversals=0;};
 std::array<Leg,3> leg{}; std::array<double,2001> decay{};
 Impulse(){for(int i=0;i<=2000;++i)decay[i]=std::exp(-double(i)/8000.);}
 void reset(Quote q){last=q;init=true;vol=10.;double m=.5*(q.a+q.b);for(auto&l:leg){l={};l.origin=l.ext=m;l.begin=l.peak=q.t;}}
 void observe(Quote q){if(!init||q.t-last.t>MAX_GAP){reset(q);return;}if(q.t<last.t)throw std::runtime_error("impulse chronology");int dt=int(q.t-last.t),db=q.b-last.b,da=q.a-last.a;double m=.5*(q.a+q.b),delta=.5*(db+da);double a=std::max(.025,1.-decay[dt]);vol+=a*(std::abs(delta)-vol);double scale=std::max({3.,vol*2.5,(q.a-q.b)*.5});
 for(int k=0;k<3;++k){auto&l=leg[k];double h=scale*(k==0?1.5:k==1?3.:6.);l.travel+=std::abs(delta);l.sync+=db*double(da)>0?std::abs(delta):0.;if(!l.dir){if(std::abs(m-l.origin)>=h){l.dir=m>l.origin?1:-1;l.ext=m;l.peak=q.t;}}else if(l.dir*(m-l.ext)>0){l.ext=m;l.peak=q.t;}else if(l.dir*(l.ext-m)>=h){l.prev=l.dir*(l.ext-l.origin);l.prevdur=l.peak-l.begin;l.origin=l.ext;l.begin=l.peak;l.dir=-l.dir;l.ext=m;l.peak=q.t;l.travel=std::abs(m-l.origin);l.sync=db*double(da)>0?std::abs(delta):0.;++l.reversals;}}last=q;}
 std::array<float,N> features()const{std::array<float,N> x{};double m=.5*(last.a+last.b),scale=std::max({3.,vol*2.5,(last.a-last.b)*.5});for(int k=0;k<3;++k){const auto&l=leg[k];int i=12*k;double ext=l.dir*(l.ext-l.origin),ret=l.dir*(l.ext-m);x[i]=l.dir;x[i+1]=float(ext/100.);x[i+2]=float(ret/100.);x[i+3]=float(ret/std::max(1.,ext));x[i+4]=float((last.t-l.begin)/1000.);x[i+5]=float((last.t-l.peak)/1000.);x[i+6]=float(ext/(1.+l.travel));x[i+7]=float(l.sync/(1.+l.travel));x[i+8]=float(l.prev/100.);x[i+9]=float(l.prevdur/1000.);x[i+10]=float(ext/scale);x[i+11]=float(l.reversals);}return x;}
};
