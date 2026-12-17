#pragma once
#include "context.hpp"
#include "normalize.hpp"
#include "../LN38/path.hpp"
#include "../LN36/forward.hpp"
struct Forward39 {
 Forward parent;Context39 ctx;PathState path;Normalizer39 norm;std::string family;int mode;double th,prev=0;I prev_t=-1000000000000000000LL,last=-1000000000000000000LL;
 Forward39(const std::string&dir,const std::string&f,int m,double threshold):parent(dir,"confirmed",threshold),family(f),mode(m),th(threshold){if(f!="context"&&f!="norm")throw std::runtime_error("family");}
 void observe(Quote q){if(family=="context"){ctx.observe(q);path.observe(q);}}
 Forward::Decision decide(const MarketRuntime::Snapshot&s){if(s.channel!=0)return{s.t,0,-1e6f,false};double dv=parent.d.predict(s.x),c=parent.c.predict(s.x),fast=parent.fast.predict(s.x);I dt=s.t-prev_t;if(dt>3000)prev=0;else prev*=std::exp(-dt/1200.);double v=.65*dv+.35*fast,sm=.75*v+.25*prev,d=sm*(v*prev>0?1.:.75)*(sm*s.x[123]>0?1.:.85);prev=sm;prev_t=s.t;d=float(d);int side=d>=0?1:-1;double score=float(c+std::abs(d));
  if(family=="norm")score=norm.update(s.t,score,mode);else if(mode){auto p=path.features();auto h=ctx.features();double rec=std::tanh((p[0]+.5*p[10])/(.15+p[13])),tr=std::tanh(3*h[16]),tr15=std::tanh(3*h[24]),sg=rec>0?1.:rec<0?-1.:0.,align=rec*std::max(0.,tr*sg),pull=std::max(0.,-p[31]*sg),act=std::clamp(std::log((h[3]+.5)/(h[19]+.5)),-2.,2.),sr=std::clamp(s.x[27]/(.01+h[21])-1.,-1.,2.);double adj=.12*align;if(mode==3)adj=.15*align*(.5+.5*std::max(0.,tr15*sg))*(.5+.5*std::tanh(2*pull));if(mode==4)adj=.10*align*(1+.25*std::tanh(act))*(1-.25*std::tanh(sr));if(mode==1)score+=adj*side;else{d+=adj;side=d>=0?1:-1;score=c+std::abs(d);}}
  float sf=float(score);bool ok=sf>=th&&s.t-last>=1500;if(ok)last=s.t;return{s.t,side,sf,ok};}
};
