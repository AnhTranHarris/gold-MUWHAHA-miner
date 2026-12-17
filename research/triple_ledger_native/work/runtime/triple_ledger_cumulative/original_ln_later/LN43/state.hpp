#pragma once
#include "../LN42/hold.hpp"
#include <array>
#include <cmath>
#include <algorithm>
// Observed state only. All prices in cents. Timer before equal-ms quote.
struct State43 {
 static constexpr int N=33,S=18;
 static constexpr std::array<I,S> clock{100,250,500,750,1000,1500,2000,3000,4000,5000,6500,8000,10000,12000,16000,20000,24000,28000};
 Hold42 h; double up=0,dn=0,vol=0,sp=0,spreadflow=0,shortflow=0,prevvol=0,quoteimb=0; I trough_t=0;
 void start(Quote q,int side){h.start(q,side);up=dn=vol=spreadflow=shortflow=prevvol=quoteimb=0;sp=q.a-q.b;trough_t=q.t;}
 void observe(Quote q){double dt=std::max(0.,double(q.t-h.last.t));double a=std::exp(-dt/750.),b=std::exp(-dt/2500.),c=std::exp(-dt/250.);int v=h.value(q),d=v-h.mark,sd=(q.a-q.b)-(h.last.a-h.last.b);int db=q.b-h.last.b,da=q.a-h.last.a;up=a*up+std::max(d,0);dn=a*dn+std::max(-d,0);vol=b*vol+double(d)*d;prevvol=b*prevvol+std::abs(d);sp=b*sp+(1-b)*(q.a-q.b);spreadflow=a*spreadflow+sd;shortflow=c*shortflow+d;quoteimb=a*quoteimb+h.side*(db-da);if(v<h.trough)trough_t=q.t;h.observe(q);}
 std::array<float,N> features(I now)const{auto f=h.features(now);std::array<float,N> x{};std::copy(f.begin(),f.end(),x.begin());auto sat=[](double z){return float(std::tanh(z));};x[17]=sat(up/100);x[18]=sat(dn/100);x[19]=float((up-dn)/(up+dn+1));x[20]=sat(std::sqrt(vol)/100);x[21]=sat(prevvol/100);x[22]=sat((h.last.a-h.last.b-sp)/25);x[23]=sat(spreadflow/25);x[24]=sat(shortflow/40);x[25]=sat(quoteimb/40);x[26]=sat((now-trough_t)/3000.);x[27]=float((now-h.entry.t)/30000.);x[28]=sat((h.mark-h.trough)/(25+std::sqrt(vol)));x[29]=sat((h.peak-h.mark)/(25+std::sqrt(vol)));x[30]=sat(h.fast/50-h.slow/100);x[31]=sat((h.peak-h.trough)/100.);x[32]=float(h.side);return x;}
};
