#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include "profit_engine.hpp"
// Each quote is an observation, not executed volume or order-book depth.
// 4 elapsed-time filters, each with 12 signed/unsigned quote-event intensities.
struct Flow {
 static constexpr int K=4,D=12,N=K*D+12;
 static constexpr int tau[K]={250,1500,8000,30000};
 std::array<std::array<float,D>,K> s{};std::array<std::array<float,2001>,K> decay{};
 Quote last{}; bool init=false; I bidtime=0,asktime=0,runtime=0,change_time=0;int run=0,dir=0;float runmove=0;int last_db=0,last_da=0;
 Flow(){for(int k=0;k<K;++k)for(int j=0;j<=2000;++j)decay[k][j]=std::exp(-float(j)/tau[k]);}
 void reset(Quote q){s={};last=q;init=true;bidtime=asktime=runtime=change_time=q.t;run=dir=0;runmove=0;last_db=last_da=0;}
 void observe(Quote q){if(q.b<=0||q.a<q.b||(init&&q.t<last.t))throw std::runtime_error("invalid quote");if(!init||q.t-last.t>MAX_GAP){reset(q);return;}int dt=int(q.t-last.t),db=q.b-last.b,da=q.a-last.a,mid=db+da,sp=da-db;int d=(mid>0)-(mid<0);float v[D]={float(db)*.01f,float(da)*.01f,float(std::abs(db)+std::abs(da))*.01f,float(db>0)-float(db<0),float(da>0)-float(da<0),float((db!=0)&&(da==0)),float((da!=0)&&(db==0)),float(db>0&&da>0)-float(db<0&&da<0),float(db*double(da)<0),float(sp)*.01f,1.f,float(d!=0&&dir!=0&&d!=dir)};
 for(int k=0;k<K;++k){float f=decay[k][dt];for(int h=0;h<D;++h)s[k][h]=f*s[k][h]+v[h];}
 if(db){bidtime=q.t;}if(da){asktime=q.t;}if(d){if(d!=dir){run=0;runtime=q.t;runmove=0;}++run;runmove+=mid*.005f;dir=d;change_time=q.t;}last_db=db;last_da=da;last=q;}
 std::array<float,N> features()const{std::array<float,N>x{};for(int k=0;k<K;++k){auto&v=s[k];float n=std::max(1.f,v[10]);int i=k*D; x[i]=v[0];x[i+1]=v[1];x[i+2]=v[2];x[i+3]=v[3]/n;x[i+4]=v[4]/n;x[i+5]=v[5]/n;x[i+6]=v[6]/n;x[i+7]=v[7]/n;x[i+8]=v[8]/n;x[i+9]=v[9];x[i+10]=v[10]*1000.f/tau[k];x[i+11]=v[11]/n;}
 int i=K*D;x[i]=float(last.t-bidtime)*.001f;x[i+1]=float(last.t-asktime)*.001f;x[i+2]=float(bidtime-asktime)*.001f;x[i+3]=float(last.t-runtime)*.001f;x[i+4]=float(run*dir);x[i+5]=runmove;x[i+6]=float(last.t-change_time)*.001f;x[i+7]=float(last_db)*.01f;x[i+8]=float(last_da)*.01f;x[i+9]=float(dir);x[i+10]=s[0][10]*1000.f/tau[0]-s[2][10]*1000.f/tau[2];x[i+11]=(s[0][0]+s[0][1])/(.01f+s[0][2]);return x;}
};
