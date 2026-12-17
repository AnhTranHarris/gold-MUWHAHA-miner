#include <zlib.h>
#include <bits/stdc++.h>
#include "observer.hpp"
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
struct TrainRow{int y,w,on,barrier;float x[B];};
struct Pending{I end;double b,a,step;TrainRow r;};
int main(int argc,char**argv){if(argc<4)return 2;bool train=string(argv[2])=="train";vector<Target> ts;array<Forest,4> fs; if(train){ifstream in(argv[3]);Target a;while(in>>a.id>>a.ord>>a.t>>a.exit>>a.side)ts.push_back(a);if(ts.empty())return 3;}else{if(argc!=7)return 2;for(int j=0;j<4;j++)fs[j].read(argv[3+j]);}gzFile z=gzopen(argv[1],"rb");if(!z)return 4;gzbuffer(z,1<<20);char l[512];gzgets(z,l,512);Q q,last;auto read=[&](Q&k){if(!gzgets(z,l,512))return false;char*p=l,*e;I sec=strtoll(p,&e,10);p=e+1;k.t=strtoll(p,&e,10);p=e+1;k.b=llround(strtod(p,&e)*100);p=e+1;k.a=llround(strtod(p,&e)*100);if(sec!=k.t/1000||k.b<=0||k.a<k.b)throw runtime_error("bad quote");return true;};if(!read(q))return 5;Market market;double origin=.5*(q.b+q.a);I rows=0,grid=-1,cand=0,sampled=0;size_t ix=0,fx=0;deque<Pending> pending;struct Row{I t,fill;float x[B];float out[8];};vector<Row> batch;batch.reserve(8192);auto flush=[&](){
#pragma omp parallel for schedule(static) num_threads(4)
 for(size_t i=0;i<batch.size();i++){auto&r=batch[i];double p[3];for(int j=0;j<4;j++){fs[j].score(r.x,p);r.out[2*j]=p[1];r.out[2*j+1]=p[2];}}for(auto&r:batch){fwrite(&r.t,8,1,stdout);fwrite(&r.fill,8,1,stdout);fwrite(r.x,4,B,stdout);fwrite(r.out,4,8,stdout);}batch.clear();};setvbuf(stdout,nullptr,_IOFBF,1<<20);
while(true){I t=q.t;do{last=q;rows++;if(train){ // future paths are offline labels only, including all source quotes in stable order
 while(!pending.empty()&&pending.front().end<t){auto&p=pending.front();fwrite(&p.r,sizeof(TrainRow),1,stdout);pending.pop_front();sampled++;}
 for(auto&p:pending){if(p.r.barrier==0){if(q.b-p.a>=p.step)p.r.barrier=1;else if(p.b-q.a>=p.step)p.r.barrier=2;}}
 }if(!read(q)){q.t=-1;break;}if(q.t<t)throw runtime_error("time order");}while(q.t==t);market.push(t,.5*(last.b+last.a)-origin,last.a-last.b);if(q.t<0)break;if(t/250==grid)continue;grid=t/250;cand++;if(train){while(ix+1<ts.size()&&abs(ts[ix+1].t-q.t)<=abs(ts[ix].t-q.t))ix++;while(fx<ts.size()&&ts[fx].t<t+1001)fx++;int label=abs(ts[ix].t-q.t)<=1000?(ts[ix].side>0?1:2):0;int w=label?4:64;if(mix(uint64_t(t)^uint64_t(rows))%w)continue;Pending p{};p.end=q.t+5000;p.b=q.b;p.a=q.a;p.r.y=label;p.r.w=w;p.r.on=fx<ts.size()&&ts[fx].t<=t+5000;market.feat(t,p.r.x);p.step=max(10.,.5*expm1(p.r.x[1]));pending.push_back(p);}else{Row r;r.t=t;r.fill=q.t;market.feat(t,r.x);batch.push_back(r);if(batch.size()==8192)flush();}}
if(!train)flush();if(gzclose(z)!=Z_OK)return 6;fprintf(stderr,"rows=%lld candidates=%lld sampled=%lld pending=%zu\n",(long long)rows,(long long)cand,(long long)sampled,pending.size());}
