#pragma once
#include <bits/stdc++.h>
#include <zlib.h>
namespace ln15 {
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

using namespace std;
constexpr int G=64,F=176,B=320;
struct C{double tm=0,tm2=0,qt=0,qw=0,sw=0,spw=0,up=0,dn=0,sq=0,n=0;};
struct N{I t;double p;C c;};
struct Window{
 I h;deque<N> q;deque<pair<I,double>> hi,lo;double ef=0,es=0,eff=0,ess=0,sig=0,prev_mac=0,mac=0,atr=1;double o=0,bh=0,bl=0,bc=0,pc=0,seed=0;int bars=0;I bar=-1;
 Window(I k):h(k){}
 void reset(I t,double p){q.clear();hi.clear();lo.clear();ef=es=eff=ess=p;sig=mac=prev_mac=0;atr=1;bars=0;seed=0;bar=t/h;o=bh=bl=bc=pc=p;}
 void push(I t,double p,double dt,const C&c){
  while(q.size()>1&&q[1].t<=t-h)q.pop_front();q.push_back({t,p,c});while(!hi.empty()&&hi.front().first<t-h)hi.pop_front();while(!lo.empty()&&lo.front().first<t-h)lo.pop_front();while(!hi.empty()&&hi.back().second<=p)hi.pop_back();while(!lo.empty()&&lo.back().second>=p)lo.pop_back();hi.emplace_back(t,p);lo.emplace_back(t,p);
  // use strictly causal current observation; elapsed-time adaptive filter gains
  double af=-expm1(-dt/(h*.2)),as=-expm1(-dt/(h*.65)),ag=-expm1(-dt/(h*.15));
  ef+=af*(p-ef);es+=as*(p-es);eff+=af*(ef-eff);ess+=as*(es-ess);prev_mac=mac;mac=(2*ef-eff)-(2*es-ess);sig+=ag*(mac-sig);
  I k=t/h;if(k!=bar){double tr=max({bh-bl,abs(bh-pc),abs(bl-pc)});if(bars<14){seed+=tr;bars++;atr=seed/bars;}else atr=(13*atr+tr)/14;pc=bc;bar=k;o=bh=bl=p;}bh=max(bh,p);bl=min(bl,p);bc=p;
 }
 void feat(I t,double p,const C&c,float*g,float*f,float*b,float*k){
  auto& a=q.front();double elapsed=max(1.,double(t-max(a.t,t-h)));double overlap=max(0.,double(t-h-a.t));double base=a.c.tm+a.p*overlap;double base2=a.c.tm2+a.p*a.p*overlap;
  double tw=(c.tm-base)/elapsed, var=max(0.,(c.tm2-base2)/elapsed-tw*tw);if(t==a.t){tw=p;var=0;}
  double n=max(1.,c.n-a.c.n),qw=max(1e-9,c.qw-a.c.qw),sw=max(1e-9,c.sw-a.c.sw);double qm=(c.qt-a.c.qt)/qw,sm=(c.spw-a.c.spw)/sw;if(c.qw==a.c.qw)qm=sm=p;
  double up=max(0.,c.up-a.c.up),dn=max(0.,c.dn-a.c.dn),rv=max(0.,c.sq-a.c.sq),hh=max(a.p,hi.front().second),ll=min(a.p,lo.front().second),rng=hh-ll,scale=max(1.,sqrt(rv));double ret=p-a.p,effi=ret/(1+up+dn);double vol=max(1.,atr);double tr=max({bh-bl,abs(bh-pc),abs(bl-pc)});double liveatr=(13*atr+tr)/14;
  g[0]=ret/scale;g[1]=log1p(rng);g[2]=(2*p-hh-ll)/max(1.,rng);g[3]=effi;g[4]=log1p(n);g[5]=log1p(rv);g[6]=(p-tw)/max(1.,sqrt(var));g[7]=log1p(var);
  f[0]=(p-ef)/scale;f[1]=(p-es)/scale;f[2]=(ef-es)/scale;f[3]=(p-(2*ef-eff))/scale;f[4]=mac/scale;f[5]=(mac-sig)/scale;f[6]=(mac-prev_mac)/scale;f[7]=(up-dn)/(1+up+dn);f[8]=(p-qm)/scale;f[9]=(p-sm)/scale;f[10]=(qm-tw)/scale;f[11]=(sm-tw)/scale;f[12]=(p-tw)/scale;f[13]=(mac-sig)*effi/scale;
  b[0]=(p-o)/vol;b[1]=(2*p-bh-bl)/max(1.,bh-bl);b[2]=log1p(bh-bl);b[3]=log1p(vol);b[4]=log1p(max(1.,liveatr));b[5]=(p-pc)/vol;
  bool rising=lo.front().first<hi.front().first;double u=(p-ll)/max(1.,rng),re=rising?1-u:u;
  k[0]=rising?1:-1;k[1]=re;k[2]=log1p(double(t-hi.front().first)/1000);k[3]=log1p(double(t-lo.front().first)/1000);
  double best=2;for(double ratio:{.236,.382,.5,.618,.786,1.,1.272,1.618})if(abs(re-ratio)<abs(best))best=re-ratio;
  k[4]=best;k[5]=(re-.618)*rng/scale;k[6]=(re-.382)*rng/scale;
  double step=max(10.,max(2*sqrt(var),.5*scale));double z=(p-tw)/step;double cell=floor(z);k[7]=z;k[8]=z-cell-.5;k[9]=(p-qm)/step;k[10]=effi*(z-cell-.5);k[11]=log1p(step);
 }
};
struct Market{array<Window,8>w{Window(5000),Window(10000),Window(15000),Window(20000),Window(30000),Window(45000),Window(60000),Window(180000)};I last=-1;double p=0;C c;void push(I t,double v,double sp){bool reset=last<0||t-last>360000;double dt=reset?0:t-last;if(reset){c={};p=v;for(auto&z:w)z.reset(t,v);}double d=v-p,sw=1/max(1.,sp);c.tm+=p*dt;c.tm2+=p*p*dt;c.qt+=v;c.qw++;c.sw+=sw;c.spw+=sw*v;c.up+=max(0.,d);c.dn+=max(0.,-d);c.sq+=d*d;c.n++;for(auto&z:w)z.push(t,v,dt,c);p=v;last=t;}void feat(I t,float*x){for(int i=0;i<8;i++)w[i].feat(t,p,c,x+8*i,x+G+14*i,x+F+6*i,x+224+12*i);}};

}
namespace ln16 {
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

using namespace std;
constexpr int G=64,F=176,B=416;
struct C{double tm=0,tm2=0,qt=0,qw=0,sw=0,spw=0,up=0,dn=0,sq=0,n=0;};
struct N{I t;double p;C c;};
struct Window{
 I h;deque<N> q;deque<pair<I,double>> hi,lo;double ef=0,es=0,eff=0,ess=0,sig=0,prev_mac=0,mac=0,atr=1;double o=0,bh=0,bl=0,bc=0,pc=0,seed=0;int bars=0;I bar=-1;
 Window(I k):h(k){}
 void reset(I t,double p){q.clear();hi.clear();lo.clear();ef=es=eff=ess=p;sig=mac=prev_mac=0;atr=1;bars=0;seed=0;bar=t/h;o=bh=bl=bc=pc=p;}
 void push(I t,double p,double dt,const C&c){
  while(q.size()>1&&q[1].t<=t-h)q.pop_front();q.push_back({t,p,c});while(!hi.empty()&&hi.front().first<t-h)hi.pop_front();while(!lo.empty()&&lo.front().first<t-h)lo.pop_front();while(!hi.empty()&&hi.back().second<=p)hi.pop_back();while(!lo.empty()&&lo.back().second>=p)lo.pop_back();hi.emplace_back(t,p);lo.emplace_back(t,p);
  // use strictly causal current observation; elapsed-time adaptive filter gains
  double af=-expm1(-dt/(h*.2)),as=-expm1(-dt/(h*.65)),ag=-expm1(-dt/(h*.15));
  ef+=af*(p-ef);es+=as*(p-es);eff+=af*(ef-eff);ess+=as*(es-ess);prev_mac=mac;mac=(2*ef-eff)-(2*es-ess);sig+=ag*(mac-sig);
  I k=t/h;if(k!=bar){double tr=max({bh-bl,abs(bh-pc),abs(bl-pc)});if(bars<14){seed+=tr;bars++;atr=seed/bars;}else atr=(13*atr+tr)/14;pc=bc;bar=k;o=bh=bl=p;}bh=max(bh,p);bl=min(bl,p);bc=p;
 }
 void feat(I t,double p,const C&c,float*g,float*f,float*b,float*k){
  auto& a=q.front();double elapsed=max(1.,double(t-max(a.t,t-h)));double overlap=max(0.,double(t-h-a.t));double base=a.c.tm+a.p*overlap;double base2=a.c.tm2+a.p*a.p*overlap;
  double tw=(c.tm-base)/elapsed, var=max(0.,(c.tm2-base2)/elapsed-tw*tw);if(t==a.t){tw=p;var=0;}
  double n=max(1.,c.n-a.c.n),qw=max(1e-9,c.qw-a.c.qw),sw=max(1e-9,c.sw-a.c.sw);double qm=(c.qt-a.c.qt)/qw,sm=(c.spw-a.c.spw)/sw;if(c.qw==a.c.qw)qm=sm=p;
  double up=max(0.,c.up-a.c.up),dn=max(0.,c.dn-a.c.dn),rv=max(0.,c.sq-a.c.sq),hh=max(a.p,hi.front().second),ll=min(a.p,lo.front().second),rng=hh-ll,scale=max(1.,sqrt(rv));double ret=p-a.p,effi=ret/(1+up+dn);double vol=max(1.,atr);double tr=max({bh-bl,abs(bh-pc),abs(bl-pc)});double liveatr=(13*atr+tr)/14;
  g[0]=ret/scale;g[1]=log1p(rng);g[2]=(2*p-hh-ll)/max(1.,rng);g[3]=effi;g[4]=log1p(n);g[5]=log1p(rv);g[6]=(p-tw)/max(1.,sqrt(var));g[7]=log1p(var);
  f[0]=(p-ef)/scale;f[1]=(p-es)/scale;f[2]=(ef-es)/scale;f[3]=(p-(2*ef-eff))/scale;f[4]=mac/scale;f[5]=(mac-sig)/scale;f[6]=(mac-prev_mac)/scale;f[7]=(up-dn)/(1+up+dn);f[8]=(p-qm)/scale;f[9]=(p-sm)/scale;f[10]=(qm-tw)/scale;f[11]=(sm-tw)/scale;f[12]=(p-tw)/scale;f[13]=(mac-sig)*effi/scale;
  b[0]=(p-o)/vol;b[1]=(2*p-bh-bl)/max(1.,bh-bl);b[2]=log1p(bh-bl);b[3]=log1p(vol);b[4]=log1p(max(1.,liveatr));b[5]=(p-pc)/vol;
  bool rising=lo.front().first<hi.front().first;double u=(p-ll)/max(1.,rng),re=rising?1-u:u;
  k[0]=rising?1:-1;k[1]=re;k[2]=log1p(double(t-hi.front().first)/1000);k[3]=log1p(double(t-lo.front().first)/1000);
  double best=2;for(double ratio:{.236,.382,.5,.618,.786,1.,1.272,1.618})if(abs(re-ratio)<abs(best))best=re-ratio;
  k[4]=best;k[5]=(re-.618)*rng/scale;k[6]=(re-.382)*rng/scale;
  double step=max(10.,max(2*sqrt(var),.5*scale));double z=(p-tw)/step;double cell=floor(z);k[7]=z;k[8]=z-cell-.5;k[9]=(p-qm)/step;k[10]=effi*(z-cell-.5);k[11]=log1p(step);
 }
};
struct Lattice {
 I h,last=-1,cross=-1,flip=-1; double anchor=0,step=10,runstart=0,prior=0,net=0,travel=0,reversal=0;int dir=0,run=0;
 Lattice(I k):h(k){}
 void reset(I t,double p,double vol){last=cross=flip=t;anchor=runstart=p;step=max(10.,.35*vol);prior=net=travel=reversal=0;dir=run=0;}
 void push(I t,double p,double vol,bool fresh){if(fresh||last<0){reset(t,p,vol);return;}double dec=exp(-double(t-last)/h);net*=dec;travel*=dec;reversal*=dec;last=t;double d=(p-anchor)/step;int n=d>=1?int(floor(d)):d<=-1?int(ceil(d)):0;if(!n)return;int sign=n>0?1:-1;double old=anchor;anchor+=n*step;net+=n;travel+=abs(n);if(sign!=dir){if(dir){prior=abs(old-runstart);reversal+=1;flip=t;}runstart=old;run=0;dir=sign;}run+=abs(n);cross=t;step=max(10.,.35*vol);}
 void feat(I t,double p,float*x){double z=(p-anchor)/step,leg=abs(p-runstart)/max(step,prior),best=10.;for(double r:{1.,1.272,1.618,2.618})if(abs(leg-r)<abs(best))best=leg-r;x[0]=z;x[1]=log1p(double(t-cross)/1000);x[2]=dir*log1p(run);x[3]=net/(1+travel);x[4]=log1p(travel);x[5]=log1p(reversal);x[6]=prior/step;x[7]=leg;x[8]=best;x[9]=log1p(double(t-flip)/1000);x[10]=log1p(step);x[11]=dir*z;}
};
struct Market{array<Window,8>w{Window(5000),Window(10000),Window(15000),Window(20000),Window(30000),Window(45000),Window(60000),Window(180000)};array<Lattice,8>l{Lattice(5000),Lattice(10000),Lattice(15000),Lattice(20000),Lattice(30000),Lattice(45000),Lattice(60000),Lattice(180000)};I last=-1;double p=0;C c;void push(I t,double v,double sp){bool reset=last<0||t-last>360000;double dt=reset?0:t-last;if(reset){c={};p=v;for(auto&z:w)z.reset(t,v);}double d=v-p,sw=1/max(1.,sp);c.tm+=p*dt;c.tm2+=p*p*dt;c.qt+=v;c.qw++;c.sw+=sw;c.spw+=sw*v;c.up+=max(0.,d);c.dn+=max(0.,-d);c.sq+=d*d;c.n++;for(int i=0;i<8;i++){w[i].push(t,v,dt,c);l[i].push(t,v,w[i].atr,reset);}p=v;last=t;}void feat(I t,float*x){for(int i=0;i<8;i++){w[i].feat(t,p,c,x+8*i,x+G+14*i,x+F+6*i,x+224+12*i);l[i].feat(t,p,x+320+12*i);}}};

}
namespace lnr1 {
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

using namespace std;
constexpr int G=64,F=176,B=320;
struct C{double tm=0,tm2=0,qt=0,qw=0,sw=0,spw=0,up=0,dn=0,sq=0,n=0;};
struct N{I t;double p;C c;};
struct Window{
 I h;deque<N> q;deque<pair<I,double>> hi,lo;double ef=0,es=0,eff=0,ess=0,sig=0,prev_mac=0,mac=0,atr=1;double o=0,bh=0,bl=0,bc=0,pc=0,seed=0;int bars=0;I bar=-1;
 Window(I k):h(k){}
 void reset(I t,double p){q.clear();hi.clear();lo.clear();ef=es=eff=ess=p;sig=mac=prev_mac=0;atr=1;bars=0;seed=0;bar=t/h;o=bh=bl=bc=pc=p;}
 void push(I t,double p,double dt,const C&c){
  while(q.size()>1&&q[1].t<=t-h)q.pop_front();q.push_back({t,p,c});while(!hi.empty()&&hi.front().first<t-h)hi.pop_front();while(!lo.empty()&&lo.front().first<t-h)lo.pop_front();while(!hi.empty()&&hi.back().second<=p)hi.pop_back();while(!lo.empty()&&lo.back().second>=p)lo.pop_back();hi.emplace_back(t,p);lo.emplace_back(t,p);
  // use strictly causal current observation; elapsed-time adaptive filter gains
  double af=-expm1(-dt/(h*.2)),as=-expm1(-dt/(h*.65)),ag=-expm1(-dt/(h*.15));
  ef+=af*(p-ef);es+=as*(p-es);eff+=af*(ef-eff);ess+=as*(es-ess);prev_mac=mac;mac=(2*ef-eff)-(2*es-ess);sig+=ag*(mac-sig);
  I k=t/h;if(k!=bar){double tr=max({bh-bl,abs(bh-pc),abs(bl-pc)});if(bars<14){seed+=tr;bars++;atr=seed/bars;}else atr=(13*atr+tr)/14;pc=bc;bar=k;o=bh=bl=p;}bh=max(bh,p);bl=min(bl,p);bc=p;
 }
 void feat(I t,double p,const C&c,float*g,float*f,float*b,float*k){
  auto& a=q.front();double elapsed=max(1.,double(t-max(a.t,t-h)));double overlap=max(0.,double(t-h-a.t));double base=a.c.tm+a.p*overlap;double base2=a.c.tm2+a.p*a.p*overlap;
  double tw=(c.tm-base)/elapsed, var=max(0.,(c.tm2-base2)/elapsed-tw*tw);if(t==a.t){tw=p;var=0;}
  double n=max(1.,c.n-a.c.n),qw=max(1e-9,c.qw-a.c.qw),sw=max(1e-9,c.sw-a.c.sw);double qm=(c.qt-a.c.qt)/qw,sm=(c.spw-a.c.spw)/sw;if(c.qw==a.c.qw)qm=sm=p;
  double up=max(0.,c.up-a.c.up),dn=max(0.,c.dn-a.c.dn),rv=max(0.,c.sq-a.c.sq),hh=max(a.p,hi.front().second),ll=min(a.p,lo.front().second),rng=hh-ll,scale=max(1.,sqrt(rv));double ret=p-a.p,effi=ret/(1+up+dn);double vol=max(1.,atr);double tr=max({bh-bl,abs(bh-pc),abs(bl-pc)});double liveatr=(13*atr+tr)/14;
  g[0]=ret/scale;g[1]=log1p(rng);g[2]=(2*p-hh-ll)/max(1.,rng);g[3]=effi;g[4]=log1p(n);g[5]=log1p(rv);g[6]=(p-tw)/max(1.,sqrt(var));g[7]=log1p(var);
  f[0]=(p-ef)/scale;f[1]=(p-es)/scale;f[2]=(ef-es)/scale;f[3]=(p-(2*ef-eff))/scale;f[4]=mac/scale;f[5]=(mac-sig)/scale;f[6]=(mac-prev_mac)/scale;f[7]=(up-dn)/(1+up+dn);f[8]=(p-qm)/scale;f[9]=(p-sm)/scale;f[10]=(qm-tw)/scale;f[11]=(sm-tw)/scale;f[12]=(p-tw)/scale;f[13]=(mac-sig)*effi/scale;
  b[0]=(p-o)/vol;b[1]=(2*p-bh-bl)/max(1.,bh-bl);b[2]=log1p(bh-bl);b[3]=log1p(vol);b[4]=log1p(max(1.,liveatr));b[5]=(p-pc)/vol;
  bool rising=lo.front().first<hi.front().first;double u=(p-ll)/max(1.,rng),re=rising?1-u:u;
  k[0]=rising?1:-1;k[1]=re;k[2]=log1p(double(t-hi.front().first)/1000);k[3]=log1p(double(t-lo.front().first)/1000);
  double best=2;for(double ratio:{.236,.382,.5,.618,.786,1.,1.272,1.618})if(abs(re-ratio)<abs(best))best=re-ratio;
  k[4]=best;k[5]=(re-.618)*rng/scale;k[6]=(re-.382)*rng/scale;
  double step=max(10.,max(2*sqrt(var),.5*scale));double z=(p-tw)/step;double cell=floor(z);k[7]=z;k[8]=z-cell-.5;k[9]=(p-qm)/step;k[10]=effi*(z-cell-.5);k[11]=log1p(step);
 }
};
struct Market{array<Window,8>w{Window(5000),Window(10000),Window(15000),Window(20000),Window(30000),Window(45000),Window(60000),Window(180000)};I last=-1;double p=0;C c;void push(I t,double v,double sp){bool reset=last<0||t-last>360000;double dt=reset?0:t-last;if(reset){c={};p=v;for(auto&z:w)z.reset(t,v);}double d=v-p,sw=1/max(1.,sp);c.tm+=p*dt;c.tm2+=p*p*dt;c.qt+=v;c.qw++;c.sw+=sw;c.spw+=sw*v;c.up+=max(0.,d);c.dn+=max(0.,-d);c.sq+=d*d;c.n++;for(auto&z:w)z.push(t,v,dt,c);p=v;last=t;}void feat(I t,float*x){for(int i=0;i<8;i++)w[i].feat(t,p,c,x+8*i,x+G+14*i,x+F+6*i,x+224+12*i);}};

constexpr int STRUCT=360, GEOM=112;
static void features(Observer& obs,Market& geo,I t,I dt,float* x,float* y){
 float g[B];geo.feat(t,g);obs.features(x,t,dt);int k=NF,j=0;
 for(int i=0;i<8;i++){for(int z=0;z<8;z++)x[k++]=g[8*i+z];for(int z=0;z<14;z++)x[k++]=g[G+14*i+z];for(int z=0;z<6;z++)x[k++]=g[F+6*i+z];for(int z=0;z<4;z++)x[k++]=g[224+12*i+z];}
 for(int i:{0,2,4,6}){for(int z=0;z<8;z++)y[j++]=g[8*i+z];for(int z=0;z<14;z++)y[j++]=g[G+14*i+z];for(int z=0;z<6;z++)y[j++]=g[F+6*i+z];}
 if(k!=STRUCT||j!=GEOM)throw runtime_error("feature width");for(int i=0;i<STRUCT;i++)if(!isfinite(x[i]))throw runtime_error("nonfinite struct");for(int i=0;i<GEOM;i++)if(!isfinite(y[i]))throw runtime_error("nonfinite geometry");
}

}
namespace specialists_original {
inline constexpr int ix[5]={2,3,4,5,6};
inline constexpr double mu[5]={-3.0104851722717285,0.0019925052765756845,-2.3978822231292725,-1.2925319671630859,-1.2549086809158325};
inline constexpr double sd[5]={0.65944534540176392,0.29777228832244873,0.32131746411323547,0.34984478354454041,0.3566601574420929};
inline constexpr double w0[120]={-0.49227955937385559,0.45200884342193604,-0.0097833424806594849,0.13605698943138123,-0.53371733427047729,0.46956774592399597,0.28899314999580383,-0.36014997959136963,-0.39791035652160645,-0.31044858694076538,-0.34403717517852783,-0.1973634660243988,-0.24455448985099792,-0.25511136651039124,-0.4720095694065094,-0.60706049203872681,-0.25080189108848572,-0.40253177285194397,0.4958043098449707,0.56342613697052002,-0.48255914449691772,0.48516365885734558,-0.063886590301990509,-0.46268031001091003,0.19034920632839203,-0.010713748633861542,-0.049244090914726257,-0.2186114639043808,0.18960729241371155,0.33201754093170166,-0.15025019645690918,0.011730514466762543,-0.019223803654313087,0.10457161068916321,-0.19211988151073456,0.04004228487610817,-0.24355685710906982,0.050801359117031097,0.62651365995407104,0.23650597035884857,-0.029156969860196114,-0.25940686464309692,0.19330637156963348,0.12709945440292358,-0.092049024999141693,-0.053581967949867249,0.17967520654201508,-0.11775826662778854,0.025577573105692863,0.2836976945400238,0.068133190274238586,0.18387660384178162,-0.21202878654003143,-0.045353606343269348,0.40220722556114197,-0.046669427305459976,0.66518378257751465,0.16848419606685638,-0.23292446136474609,-0.25397160649299622,-0.089665785431861877,0.28532889485359192,-0.41016116738319397,0.13624486327171326,-0.31465703248977661,-0.35965427756309509,0.1284542977809906,-0.11969392001628876,-0.19811563193798065,-0.28694513440132141,0.06291508674621582,0.003138337517157197,-0.0015584357315674424,-0.32470130920410156,-0.73500341176986694,-0.66753238439559937,0.34383556246757507,0.422965407371521,-0.5745244026184082,-0.32852387428283691,0.27021774649620056,0.20429132878780365,0.2911045253276825,0.03823510929942131,-0.098214477300643921,0.057778436690568924,-0.14231596887111664,0.023943547159433365,0.53386861085891724,0.13082577288150787,0.064188040792942047,-0.47694236040115356,-0.23927187919616699,-0.20025940239429474,-0.24045595526695251,-0.1941341906785965,-0.48041495680809021,0.15856751799583435,0.21268197894096375,0.17568439245223999,0.032327707856893539,-0.65561097860336304,-0.13470382988452911,-0.064752243459224701,0.21281714737415314,-0.13585147261619568,0.26751452684402466,-0.093214049935340881,0.47796130180358887,0.59527772665023804,-0.21696805953979492,-0.52568000555038452,0.047180593013763428,0.36877986788749695,0.037727165967226028,-0.17652975022792816,0.52111214399337769,0.26051801443099976,0.21538451313972473,0.064800113439559937};
inline constexpr double b0[24]={0.36038342118263245,0.19669695198535919,0.41616639494895935,0.65283095836639404,0.68680274486541748,-0.55552268028259277,-0.71375733613967896,-0.60289973020553589,0.18672312796115875,-0.72102540731430054,-0.47588047385215759,-0.57488137483596802,-0.45737266540527344,0.44920894503593445,-0.58432000875473022,0.15967845916748047,0.37722116708755493,-0.44692039489746094,0.42894914746284485,0.37337779998779297,-0.46124827861785889,0.58877968788146973,0.62968319654464722,-0.33474251627922058};
inline constexpr double w1[72]={0.32461994886398315,0.18268360197544098,0.17859098315238953,0.30180853605270386,0.30707612633705139,-0.43074718117713928,-0.29235008358955383,-0.35249945521354675,0.10891640186309814,-0.4158097505569458,-0.44135436415672302,-0.41442403197288513,-0.1278911679983139,0.052180022001266479,-0.48110660910606384,0.18492376804351807,0.10997504740953445,-0.63708943128585815,0.10704528540372849,0.21682536602020264,-0.5442425012588501,0.25148999691009521,0.27161845564842224,-0.012018132023513317,-0.26352584362030029,0.0074500804767012596,-0.2023470550775528,-0.32353439927101135,-0.059526793658733368,0.19365762174129486,0.52035927772521973,0.40044698119163513,-0.22458565235137939,0.44172766804695129,0.50289922952651978,0.31220924854278564,0.35789608955383301,-0.17139649391174316,0.31753379106521606,-0.32747429609298706,-0.21764600276947021,0.36774078011512756,-0.48367136716842651,-0.39983341097831726,0.36372083425521851,-0.41953825950622559,-0.30655047297477722,0.29800432920455933,-0.27986529469490051,-0.21151980757713318,-0.19870938360691071,-0.21158279478549957,-0.38799652457237244,0.19363793730735779,0.34910237789154053,0.15985970199108124,0.013296326622366905,0.14278608560562134,0.36370140314102173,0.34629574418067932,0.33331328630447388,-0.2718505859375,0.34392386674880981,-0.19635333120822906,-0.36200407147407532,0.35076186060905457,0.006343131884932518,-0.13629329204559326,0.41588404774665833,-0.38363650441169739,-0.43349319696426392,0.040540348738431931};
inline constexpr double b1[3]={0.2733100950717926,-0.12892571091651917,-0.29972025752067566};
}
namespace hybrid_original {
inline constexpr int ix[7]={0,1,2,3,4,5,6};
inline constexpr double mu[7]={-3.7523019313812256,-3.7654557228088379,-3.0104851722717285,0.0019925052765756845,-2.3978822231292725,-1.2925319671630859,-1.2549086809158325};
inline constexpr double sd[7]={0.75550788640975952,0.73563045263290405,0.65944534540176392,0.29777228832244873,0.32131746411323547,0.34984478354454041,0.3566601574420929};
inline constexpr double w0[168]={0.084896981716156006,-0.14223721623420715,-0.10608594864606857,-0.37497350573539734,0.19181843101978302,0.3764890730381012,-0.0084492014721035957,-0.27945315837860107,-0.025202106684446335,0.32336881756782532,-0.12682926654815674,0.1219315379858017,0.21568965911865234,0.26465001702308655,-0.38465240597724915,0.28432410955429077,0.068992391228675842,0.040573243051767349,-0.029861196875572205,-0.038805451244115829,0.13857473433017731,0.34097564220428467,0.13083142042160034,-0.1774975061416626,-0.20822682976722717,0.18480128049850464,-0.28812119364738464,0.049816027283668518,0.64928442239761353,-0.73208791017532349,-0.11157407611608505,0.21221622824668884,-0.05582708865404129,-0.31697151064872742,-0.029024528339505196,0.1953718364238739,0.15810962021350861,0.53606176376342773,0.068489499390125275,0.61049515008926392,0.19670213758945465,0.31419894099235535,-0.1364721953868866,0.28244394063949585,-0.19520880281925201,-0.023501859977841377,0.15584634244441986,0.21362209320068359,0.54391998052597046,-0.28733670711517334,0.14695261418819427,-0.13708506524562836,0.077932298183441162,0.15364417433738708,-0.16821032762527466,0.26997038722038269,0.027597187086939812,0.1456637978553772,-0.37327510118484497,0.84129840135574341,-0.3003101646900177,-0.3895251452922821,-0.25590336322784424,0.093286924064159393,-0.028025289997458458,-0.44467663764953613,-0.045923594385385513,-0.063696607947349548,-0.090121716260910034,-0.19197794795036316,-0.36675846576690674,-0.179944708943367,0.18082433938980103,-0.072553209960460663,-0.44293352961540222,-0.4250718355178833,0.062570124864578247,-0.30167511105537415,-0.23630154132843018,-0.043153829872608185,-0.0098555134609341621,0.091132692992687225,-0.10882106423377991,0.16102193295955658,-0.45842930674552917,-0.28306445479393005,-0.45148757100105286,0.40041369199752808,-0.23134975135326385,-0.078404523432254791,-0.53603041172027588,-0.0087392888963222504,0.07023986428976059,0.09669698029756546,-0.10093656927347183,0.088132403790950775,0.2968447208404541,-0.22386395931243896,0.11841466277837753,0.066513560712337494,0.1211777999997139,-0.056933600455522537,-0.025250894948840141,0.13846321403980255,-0.10348248481750488,0.59074848890304565,-0.4048612117767334,0.23953945934772491,0.07071029394865036,0.25339230895042419,0.37232053279876709,0.16900329291820526,-0.44715002179145813,-0.13358417153358459,-0.30987277626991272,0.39383092522621155,-0.44038745760917664,0.32773452997207642,0.024122513830661774,0.10905737429857254,-0.28188470005989075,-0.21368546783924103,-0.11924956738948822,0.35902276635169983,-0.042137488722801208,0.43890306353569031,0.0032432996667921543,0.3231271505355835,-0.037795543670654297,0.046609342098236084,0.28083208203315735,0.065592378377914429,-0.25788381695747375,-0.3933694064617157,0.59201431274414062,-0.15082022547721863,-0.38067194819450378,-0.35635825991630554,0.1684546172618866,-0.43587398529052734,0.083724044263362885,0.5528331995010376,-0.11206784099340439,0.34271842241287231,0.33117681741714478,-0.40644502639770508,0.060716986656188965,0.18842163681983948,0.27314680814743042,0.32431569695472717,0.32859745621681213,0.090550214052200317,-0.46346449851989746,0.28751033544540405,-0.47349172830581665,-0.1334211677312851,0.063843995332717896,-0.31173110008239746,-0.33152654767036438,-0.085212767124176025,-0.085288546979427338,-0.33360370993614197,-0.35796231031417847,-0.38719087839126587,-0.051365159451961517,-0.060477912425994873,0.20965628325939178,-0.075048163533210754};
inline constexpr double b0[24]={0.78632259368896484,0.53352153301239014,0.62739723920822144,-0.53472691774368286,0.84332734346389771,-0.66338050365447998,-0.60454130172729492,0.7363089919090271,-0.27985659241676331,0.34189921617507935,0.49081465601921082,0.63976883888244629,0.30476990342140198,0.46182230114936829,0.17968952655792236,0.28624796867370605,0.57455885410308838,0.37678176164627075,0.53018522262573242,-0.052288949489593506,0.21784982085227966,0.36021891236305237,0.23352651298046112,-0.49498501420021057};
inline constexpr double w1[72]={0.3733896017074585,0.41804376244544983,0.1730237603187561,-0.47801008820533752,0.24081011116504669,-0.34801378846168518,-0.48691815137863159,0.050961554050445557,-0.28957602381706238,0.33848559856414795,0.23000642657279968,0.068056359887123108,0.28433680534362793,0.22952635586261749,0.078785717487335205,0.052226368337869644,0.27645304799079895,0.25189727544784546,0.43894481658935547,-0.07943832129240036,0.13981994986534119,0.21962383389472961,0.10856373608112335,-0.45815184712409973,-0.23073644936084747,-0.44443947076797485,-0.31119900941848755,0.50087839365005493,0.075550727546215057,0.28118762373924255,0.36742106080055237,-0.38211789727210999,0.22536888718605042,-0.407909095287323,-0.19041670858860016,-0.39549794793128967,-0.18938833475112915,-0.25248071551322937,-0.05863502249121666,0.24771612882614136,-0.23473723232746124,-0.22737565636634827,-0.35228809714317322,-0.054055843502283096,-0.09971272200345993,-0.11432911455631256,-0.36123520135879517,0.27105018496513367,-0.12521769106388092,-0.13542145490646362,-0.040337316691875458,0.39369776844978333,-0.49663898348808289,0.48458951711654663,0.38682594895362854,-0.30762907862663269,0.15862554311752319,-0.38516432046890259,-0.24995623528957367,-0.24207012355327606,-0.18711429834365845,-0.25409248471260071,-0.12569040060043335,-0.30367892980575562,-0.29514163732528687,-0.43342411518096924,-0.11888174712657928,0.29391652345657349,0.10551735013723373,-0.17322303354740143,-0.02457897737622261,0.19709362089633942};
inline constexpr double b1[3]={0.07944837212562561,-0.40215626358985901,-0.38988113403320312};
}
