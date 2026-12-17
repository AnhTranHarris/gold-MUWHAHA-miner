#include <zlib.h>
#include <bits/stdc++.h>
#include "observer.hpp"
#include "graph.hpp"
using namespace std;
constexpr int G=64,F=176,B=754;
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
struct Swing {
 I h,last=-1,turn=-1,cross=-1;double start=0,extreme=0,prev=0,prevsign=0,step=10,anchor=0,gstep=10,net=0,travel=0,rate=0;int dir=0,gd=0,zone=-1;double kernels[12]={};
 Swing(I v):h(v){}
 void push(I t,double p,double range,bool fresh){double scale=max(10.,range*.22);if(fresh||last<0){last=turn=cross=t;start=extreme=anchor=p;prev=prevsign=net=travel=rate=0;step=gstep=scale;dir=gd=0;zone=-1;fill(kernels,kernels+12,0.);return;}double dec=exp(-double(t-last)/h);net*=dec;travel*=dec;rate*=dec;last=t;double fast=dec*dec*dec*dec;for(int j=0;j<6;j++){kernels[j]*=fast;kernels[j+6]*=dec;}int olddir=dir;I oldcross=cross;
 if(!dir){if(abs(p-start)>=step){dir=p>start?1:-1;extreme=p;turn=t;step=scale;}}
 else if(dir*(p-extreme)>0)extreme=p;
 else if(dir*(extreme-p)>=step){prev=abs(extreme-start);prevsign=dir;start=extreme;extreme=p;dir=-dir;turn=t;step=scale;rate+=1;}
 double z=(p-anchor)/gstep;int n=z>=1?int(floor(z)):z<=-1?int(ceil(z)):0;if(n){anchor+=n*gstep;net+=n;travel+=abs(n);gd=n>0?1:-1;cross=t;gstep=scale;}auto mark=[&](int kind,int side){if(!side)return;int j=kind*2+(side<0);kernels[j]+=1;kernels[j+6]+=1;};if(dir!=olddir&&olddir)mark(0,dir);if(cross!=oldcross)mark(1,gd);int nz=-1;if(prev>0&&dir){double r=ratio(p);double rr[]={.618,1.,1.272,1.618,2.,2.618};for(int j=0;j<6;j++)if(abs(r-rr[j])<=.065){nz=j;break;}}if(nz>=0&&nz!=zone)mark(2,dir);zone=nz;}
 double ratio(double p)const{return dir?(dir*(p-start)/max(step,prev)):0.;}
 double retr(double p)const{return dir?dir*(extreme-p)/max(step,abs(extreme-start)):0.;}
 double level(double p,const double* rr,int n,bool extension)const{if(!dir||prev<=0)return 0.;double v=extension?ratio(p):retr(p),best=1e9;for(int i=0;i<n;i++)if(abs(v-rr[i])<abs(best))best=v-rr[i];return best;}
 double target(double p,const double* rr,int n)const{if(!dir||prev<=0)return p;double v=ratio(p),r=rr[0];for(int i=1;i<n;i++)if(abs(v-rr[i])<abs(v-r))r=rr[i];return start+dir*r*max(step,prev);}
 void feat(I t,double p,float*x)const{x[0]=dir;x[1]=ratio(p);x[2]=retr(p);x[3]=prevsign;x[4]=prev/step;x[5]=log1p(double(t-turn)/1000);x[6]=gd;x[7]=(p-anchor)/gstep;x[8]=net/(1+travel);x[9]=log1p(rate);}
};
struct Market{array<Window,8>w{Window(5000),Window(10000),Window(15000),Window(20000),Window(30000),Window(45000),Window(60000),Window(180000)};array<Lattice,8>l{Lattice(5000),Lattice(10000),Lattice(15000),Lattice(20000),Lattice(30000),Lattice(45000),Lattice(60000),Lattice(180000)};array<Swing,8> s{Swing(5000),Swing(10000),Swing(15000),Swing(20000),Swing(30000),Swing(45000),Swing(60000),Swing(180000)};I last=-1;double p=0;C c;void push(I t,double v,double sp){bool reset=last<0||t-last>360000;double dt=reset?0:t-last;if(reset){c={};p=v;for(auto&z:w)z.reset(t,v);}double d=v-p,sw=1/max(1.,sp);c.tm+=p*dt;c.tm2+=p*p*dt;c.qt+=v;c.qw++;c.sw+=sw;c.spw+=sw*v;c.up+=max(0.,d);c.dn+=max(0.,-d);c.sq+=d*d;c.n++;for(int i=0;i<8;i++){w[i].push(t,v,dt,c);l[i].push(t,v,w[i].atr,reset);s[i].push(t,v,w[i].hi.front().second-w[i].lo.front().second,reset);}p=v;last=t;}void feat(I t,float*x){for(int i=0;i<8;i++){w[i].feat(t,p,c,x+8*i,x+G+14*i,x+F+6*i,x+224+12*i);l[i].feat(t,p,x+320+12*i);s[i].feat(t,p,x+416+10*i);}for(int i=0;i<7;i++){auto&a=s[i];auto&b=s[i+1];float*z=x+496+8*i;z[0]=a.dir*b.dir;z[1]=a.gd*b.gd;z[2]=a.dir*b.gd;z[3]=a.ratio(p)-b.ratio(p);z[4]=a.retr(p)-b.retr(p);z[5]=asinh(double(a.turn-b.turn)/1000);z[6]=asinh(double(a.cross-b.cross)/1000);z[7]=a.net/(1+a.travel)*b.net/(1+b.travel);}const double fib[]={.618,1.,1.272,1.618,2.,2.618},uni[]={.5,1.,1.5,2.,2.5,3.},fr[]={.236,.382,.5,.618,.786},ur[]={.2,.4,.5,.6,.8};for(int kind=0;kind<2;kind++){const double*rr=kind?uni:fib;const double*rt=kind?ur:fr;for(int i=0;i<8;i++){auto&a=s[i];auto&b=s[min(i+1,7)];float*z=x+552+32*kind+4*i;z[0]=a.level(p,rr,6,true);z[1]=a.level(p,rt,5,false);double pa=a.target(p,rr,6),pb=b.target(p,rr,6);z[2]=(pa-pb)/max(a.step,b.step);z[3]=(pa-p)/a.step*(pb-p)/b.step;}}for(int i=0;i<8;i++){auto&a=s[i];float*z=x+616+12*i;for(int j=0;j<12;j++)z[j]=log1p(a.kernels[j]);}for(int i=0;i<7;i++){auto&a=s[i];auto&b=s[i+1];float*z=x+712+6*i;for(int j=0;j<3;j++){double af=a.kernels[2*j]-a.kernels[2*j+1],bf=b.kernels[2*j]-b.kernels[2*j+1],as=a.kernels[6+2*j]-a.kernels[7+2*j],bs=b.kernels[6+2*j]-b.kernels[7+2*j];z[2*j]=asinh(af*bs);z[2*j+1]=asinh(bf*as);}}}};

struct Group {I t;int firstb,firsta,lastb,lasta,maxb,mina,segment;};
struct Sample {I t,fill;int ix,y,w;float step[8],x[B];};
struct Output {I t,fill;int y,w;float x[B];float aux[8][5];};
constexpr int BL=64;constexpr I horizons[]={5000,10000,15000,20000,30000,45000,60000,180000};
int main(int argc,char**argv){if(argc<4)return 2;bool train=string(argv[2])=="train";vector<Target> ts;array<Graph,3> fs;if(train){ifstream in(argv[3]);Target a;while(in>>a.id>>a.ord>>a.t>>a.exit>>a.side)ts.push_back(a);if(ts.empty())return 3;}else{if(argc!=6)return 2;for(int j=0;j<3;j++)fs[j].read(argv[3+j]);}
gzFile z=gzopen(argv[1],"rb");if(!z)return 4;gzbuffer(z,1<<20);char l[512];gzgets(z,l,512);Q q,last;auto read=[&](Q&k){if(!gzgets(z,l,512))return false;char*p=l,*e;I sec=strtoll(p,&e,10);p=e+1;k.t=strtoll(p,&e,10);p=e+1;k.b=llround(strtod(p,&e)*100);p=e+1;k.a=llround(strtod(p,&e)*100);if(sec!=k.t/1000||k.b<=0||k.a<k.b)throw runtime_error("bad quote");return true;};if(!read(q))return 5;Market market;double origin=.5*(q.b+q.a);I rows=0,grid=-1,cand=0,sampled=0;size_t ix=0;vector<Group> groups;vector<Sample> samples;if(train){groups.reserve(10000000);samples.reserve(40000);}int seg=0;I prev=-1;
struct Row{I t,fill;float x[B];float out[6];};vector<Row> batch;batch.reserve(8192);auto flush=[&](){
#pragma omp parallel for schedule(static) num_threads(4)
for(size_t i=0;i<batch.size();i++){auto&r=batch[i];double p[3];for(int j=0;j<3;j++){fs[j].score(r.x,p);r.out[2*j]=p[1];r.out[2*j+1]=p[2];}}for(auto&r:batch){fwrite(&r.t,8,1,stdout);fwrite(&r.fill,8,1,stdout);fwrite(r.out,4,6,stdout);fwrite(r.x,4,754,stdout);}batch.clear();};setvbuf(stdout,nullptr,_IOFBF,1<<20);
while(true){I t=q.t;Group g{t,int(q.b),int(q.a),int(q.b),int(q.a),int(q.b),int(q.a),seg};if(prev>=0&&t-prev>30000)g.segment=++seg;prev=t;do{last=q;g.maxb=max(g.maxb,int(q.b));g.mina=min(g.mina,int(q.a));rows++;if(!read(q)){q.t=-1;break;}if(q.t<t)throw runtime_error("time order");}while(q.t==t);g.lastb=last.b;g.lasta=last.a;if(train)groups.push_back(g);market.push(t,.5*(last.b+last.a)-origin,last.a-last.b);if(q.t<0)break;if(t/250==grid)continue;grid=t/250;cand++;if(train){while(ix+1<ts.size()&&abs(ts[ix+1].t-q.t)<=abs(ts[ix].t-q.t))ix++;int label=abs(ts[ix].t-q.t)<=1000?(ts[ix].side>0?1:2):0;int w=label?4:64;if(mix(uint64_t(t)^uint64_t(rows))%w)continue;if(sampled++%4)continue;Sample p{};p.t=t;p.fill=q.t;p.ix=groups.size();p.y=label;p.w=w*4;for(int i=0;i<8;i++)p.step[i]=market.s[i].step;market.feat(t,p.x);samples.push_back(p);}else{Row r;r.t=t;r.fill=q.t;market.feat(t,r.x);batch.push_back(r);if(batch.size()==8192)flush();}}
if(!train)flush();else{
 int nb=(groups.size()+BL-1)/BL;vector<int> mx(nb,INT_MIN),mn(nb,INT_MAX);for(size_t i=0;i<groups.size();i++){mx[i/BL]=max(mx[i/BL],groups[i].maxb);mn[i/BL]=min(mn[i/BL],groups[i].mina);}
 vector<Output> out(samples.size());
#pragma omp parallel for schedule(dynamic,64) num_threads(2)
 for(size_t j=0;j<samples.size();j++){auto &s=samples[j];auto &r=out[j];r.t=s.t;r.fill=s.fill;r.y=s.y;r.w=s.w;copy(s.x,s.x+B,r.x);auto &f=groups[s.ix];if(f.t!=s.fill)abort();for(int h=0;h<8;h++){auto *a=r.aux[h];a[0]=0;I end=f.t+horizons[h];int e=int(upper_bound(groups.begin()+s.ix,groups.end(),end,[](I t,const Group&g){return t<g.t;})-groups.begin())-1;if(e<s.ix||groups[e].t<end-2000||groups[e].segment!=f.segment)continue;double step=max(10.,double(s.step[h]));double up=f.firsta+step,dn=f.firstb-step;int peak=INT_MIN,trough=INT_MAX,hit=0;bool found=false;for(int k=s.ix;k<=e;){if(k%BL==0&&k+BL-1<=e&&(found||(mx[k/BL]<up&&mn[k/BL]>dn))){peak=max(peak,mx[k/BL]);trough=min(trough,mn[k/BL]);k+=BL;continue;}auto &v=groups[k];peak=max(peak,v.maxb);trough=min(trough,v.mina);if(!found&&(v.maxb>=up||v.mina<=dn)){hit=v.maxb>=up&&v.mina<=dn?2:v.maxb>=up?1:-1;found=true;}k++;}a[0]=1;a[1]=hit;double ret=.5*(groups[e].lastb+groups[e].lasta-f.firstb-f.firsta)/step;a[2]=tanh(ret);a[3]=tanh((max(0,peak-f.firsta)-max(0,f.firstb-trough))/step);a[4]=log1p((max(0,peak-f.firsta)+max(0,f.firstb-trough))/step);}}
 for(auto&r:out)fwrite(&r,sizeof(r),1,stdout);
}
if(gzclose(z)!=Z_OK)return 6;fprintf(stderr,"rows=%lld candidates=%lld sampled=%zu\n",(long long)rows,(long long)cand,samples.size());}
