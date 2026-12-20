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
 array<float,F> features()const{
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
    auto first=at(st).q;double bb=first.b,aa=first.a,prevB=bb,prevA=aa,rvb=0,rva=0,cross=0,area=0,lagba=0,lagab=0,lastb=0,lasta=0,loB=bb,hiB=bb,loA=aa,hiA=aa,spSum=0,turn=0;
    int ilB=0,ihB=0,ilA=0,ihA=0,sign=0;
    for(int j=1;j<=16;j++){auto z=at(st+(i-st)*j/16).q;double b=z.b,a=z.a,db=b-prevB,da=a-prevA;
      rvb+=db*db;rva+=da*da;cross+=db*da;area+=(prevB-bb)*da-(prevA-aa)*db;lagba+=lastb*da;lagab+=lasta*db;lastb=db;lasta=da;prevB=b;prevA=a;
      if(b<loB){loB=b;ilB=j;}if(b>hiB){hiB=b;ihB=j;}if(a<loA){loA=a;ilA=j;}if(a>hiA){hiA=a;ihA=j;}
      spSum+=a-b;int ns=(db+da>0)-(db+da<0);if(ns){turn+=(sign!=0&&ns!=sign);sign=ns;}
    }
    double scale=1+sp+sqrt(rvb+rva),denom=1+rvb+rva;
    put((q.b-bb)/scale);put((q.a-aa)/scale);put(log1p(hiB-loB)/3);put(log1p(hiA-loA)/3);put((q.b-loB)/(1+hiB-loB));put((hiA-q.a)/(1+hiA-loA));put((ihB-ilB)/16.);put((ihA-ilA)/16.);put(area/denom);put((lagba-lagab)/denom);put(cross/denom);put(log1p(rvb+rva)/3);put((sp-spSum/16)/(1+spSum/16));put(turn/16.);put(log1p(double(q.t-first.t))/3);put(log1p(double(i-st))/3);put((rvb-rva)/denom);
  }
  if(p!=F)throw runtime_error("feature count");
  return x;
 }
};
int regime(const array<float,F>&x){ // 30s executable range, directional efficiency
 return 1+(x[1+6*6+4]>.78f?2:0)+(abs(x[1+6*6+2])>.23f?1:0);
}
struct Path {
 Q fill{};bool active=false,valid=true;double maxv[2]={-1e9,-1e9},minv[2]={1e9,1e9},target[2]={-1e9,-1e9},end[2]{},first[2]={-1,-1};
 I last=0;void begin(Q q){*this=Path{};fill=q;active=true;last=q.t;add(q);}
 void add(Q q){if(q.t-last>2000)valid=false;last=q.t;I age=q.t-fill.t;if(age>30000)return;for(int s=0;s<2;s++){double z=pnl(s,fill,q);maxv[s]=max(maxv[s],z);minv[s]=min(minv[s],z);end[s]=z;if(age>=15000){target[s]=max(target[s],z);if(first[s]<0&&z>=1.50)first[s]=age*.001;}}}
 bool ready()const{return valid&&target[0]>-1e8&&target[1]>-1e8;}
 array<float,2*E> labels()const{array<float,2*E> y{};for(int s=0;s<2;s++){double p=target[s],a=minv[s];float*v=y.data()+s*E;v[0]=clip(p,-20,40);v[1]=p>=1.5;v[2]=p>=3;v[3]=p>=5;v[4]=p>target[1-s]?1:p==target[1-s]?.5:0;v[5]=clip(-a,0,40);v[6]=a<-3&&p<1.5;v[7]=clip(end[s],-20,40);}return y;}
};
// The three executable policy specialists share quote geometry, but have different
// adversity and profit-persistence contracts. Both directions are evaluated offline.
struct Profile { double stop,activation,trail,trailfrac; I deadline; };
constexpr Profile profiles[3]={{2.5,1.5,.35,.25,30000},{4.5,2.0,.45,.30,60000},{6.5,3.0,.65,.34,90000}};
bool profileExit(int id,I age,double mark,double peak){
 auto p=profiles[id];return mark<=-p.stop || age>=p.deadline || (peak>=p.activation&&mark<=peak-max(p.trail,p.trailfrac*peak));
}
bool policyLabels(const Q*q,size_t f,size_t limit,array<float,2*E>&y){
 int pending[2][3]{},done[2][3]{};double peak[2]={-1e9,-1e9};int remaining=6;
 for(size_t j=f;j<limit&&q[j].t<=q[f].t+93000;++j){
   if(j>f&&q[j].t-q[j-1].t>2000)return false;
   for(int s=0;s<2;s++){double mark=pnl(s,q[f],q[j]);peak[s]=max(peak[s],mark);
    for(int k=0;k<3;k++){if(done[s][k])continue;if(pending[s][k]){y[s*E+8+k]=float(clip(mark,-25,25));done[s][k]=1;--remaining;}else if(profileExit(k,q[j].t-q[f].t,mark,peak[s]))pending[s][k]=1;}
   }
   if(!remaining){for(int s=0;s<2;s++)y[s*E+11]=y[s*E+9]>0;return true;}
 }
 return false;
}
struct EntryRow{array<float,F>x;array<float,2*E>y;float reg;};
struct HoldRow{array<float,H>x;array<float,O>y;float reg;float side;};
static_assert(sizeof(EntryRow)==(F+2*E+1)*4);static_assert(sizeof(HoldRow)==(H+O+2)*4);
array<float,H> holdfeat(int s,Q fill,Q now,double peak,double trough,double vel,double fast,double spread,double meanvol,double agePeak,const array<float,F>&entry,double pred=.0){
 double z=pnl(s,fill,now),age=(now.t-fill.t)*.001;
 array<float,H>x={1,float(age/30),float(z/5),float(peak/5),float(trough/5),float((peak-z)/5),float(vel/5),float(fast/5),float(spread/300),float(meanvol/100),float(agePeak/30),entry[3],entry[15],entry[27],entry[39],entry[43],entry[79],entry[98],entry[110],entry[127],entry[128],float(max(0.,z)/5),float(max(0.,-z)/5),float(age*z/150)};
 for(auto&v:x)v=float(clip(v));return x;
}
// Teacher mode is physically separate from tradable replay. Future quotes are never passed to Market or Decision.
void extract(Tape&t,const string&out,size_t limit){
 ofstream ef(out+".entry",ios::binary),hf(out+".hold",ios::binary);if(!ef||!hf)throw runtime_error("extract output");
 Market m;size_t rows=0,holds=0,offers=0;auto*q=t.q;
 for(size_t i=0;i<limit;i++){m.advance(q[i]);if(!m.events||i+1>=limit)continue;++offers;size_t f=i+1;if(q[f].t-q[i].t>2000)continue;
  Path p;p.begin(q[f]);size_t j=f;for(;j<limit&&q[j].t<=q[f].t+30000;j++)p.add(q[j]);
  if(j==limit||q[j].t-p.last>2000||!p.ready())continue;
  auto x=m.features();int r=regime(x);EntryRow row{x,p.labels(),float(r)};if(!policyLabels(q,f,limit,row.y))continue;ef.write((char*)&row,sizeof(row));++rows;
  // At four causal anchors, generate forward continuation labels from executable paths. 
  // State at anchor is accumulated from fill to anchor, never from its future.
  double pk[2]={-1e9,-1e9},tr[2]={1e9,1e9};I pt[2]={q[f].t,q[f].t};size_t a=f,k=f;bool valid=true;
  for(int sec:{5,15,25,45}){
   while(a<limit&&q[a].t<q[f].t+sec*1000){if(a>f&&q[a].t-q[a-1].t>2000)valid=false;for(int s=0;s<2;s++){double z=pnl(s,q[f],q[a]);if(z>pk[s]){pk[s]=z;pt[s]=q[a].t;}tr[s]=min(tr[s],z);}++a;}
   if(a>=limit||!valid||q[a].t-q[a-1].t>2000)break;
   for(int s=0;s<2;s++){double z=pnl(s,q[f],q[a]);if(z>pk[s]){pk[s]=z;pt[s]=q[a].t;}tr[s]=min(tr[s],z);}
   while(k<a&&q[k].t<q[a].t-2000)++k;
   size_t b=a+1;double high[2]={-1e9,-1e9},low[2]={1e9,1e9};bool ok=true;
   for(;b<limit&&q[b].t<=q[a].t+15000;b++){if(q[b].t-q[b-1].t>2000){ok=false;break;}for(int s=0;s<2;s++){double z=pnl(s,q[f],q[b]);high[s]=max(high[s],z);low[s]=min(low[s],z);}}
   if(!ok||b>=limit||b==a+1||q[b].t-q[b-1].t>2000)continue;
   for(int s=0;s<2;s++){
     double mark=pnl(s,q[f],q[a]),vel=mark-pnl(s,q[f],q[k]),fast=mark-pnl(s,q[f],q[a-1]);
     HoldRow h{holdfeat(s,q[f],q[a],pk[s],tr[s],vel,fast,q[a].a-q[a].b,abs(mid(q[a])-mid(q[k]))/(1+a-k),(q[a].t-pt[s])*.001,x),{},float(r),float(s)};
     h.y={float(clip(high[s]-mark,0,20)),float(clip(mark-low[s],0,20)),float(high[s]>=max(mark+.5,0.5)),float(pnl(s,q[f],q[b-1])>mark),float(clip(pnl(s,q[f],q[b-1])-mark,-20,20)),float(high[s]>=1.5)};hf.write((char*)&h,sizeof(h));++holds;
   }
  }
 }
 if(!ef||!hf)throw runtime_error("write failure");cout<<"{\"quotes\":"<<limit<<",\"offers\":"<<offers<<",\"entry_rows\":"<<rows<<",\"hold_rows\":"<<holds<<"}\n";
}
struct ForestNode{int32_t feature,left,right;float threshold,value[E];};
static_assert(sizeof(ForestNode)==16+4*E);
struct Forest{
 vector<vector<ForestNode>> trees[2];
 void load(const string&path){ifstream in(path,ios::binary);if(!in)return;uint32_t magic=0,n=0;in.read((char*)&magic,4);in.read((char*)&n,4);if(magic!=0x544c4632||!n||n>32)throw runtime_error("forest header");for(int s=0;s<2;s++)for(unsigned k=0;k<n;k++){uint32_t z=0;in.read((char*)&z,4);if(!z||z>100000)throw runtime_error("forest nodes");vector<ForestNode> t(z);if(!in.read((char*)t.data(),z*sizeof(ForestNode)))throw runtime_error("forest truncated");for(auto&v:t){if(v.feature>=F||v.left>=int(z)||v.right>=int(z)||(v.feature>=0&&(v.left<0||v.right<0)))throw runtime_error("forest node range");}trees[s].push_back(move(t));}if(in.peek()!=EOF)throw runtime_error("forest trailing bytes");}
 array<double,E> eval(const array<float,F>&x,int s)const{array<double,E>y{};for(auto&t:trees[s]){int j=0;while(t[j].feature>=0)j=x[t[j].feature]<=t[j].threshold?t[j].left:t[j].right;for(int k=0;k<E;k++)y[k]+=t[j].value[k];}for(auto&v:y)v/=trees[s].size();return y;}
};
struct Models{
 // Global + four regime-conditioned experts, independent heads per role and side.
 Forest forest;float entry[12][2][E][F]{};float hold[5][2][O][H]{};
 Models(const string&p){ifstream in(p,ios::binary);if(!in.read((char*)entry,sizeof(entry))||!in.read((char*)hold,sizeof(hold))||in.peek()!=EOF)throw runtime_error("model file schema mismatch");forest.load(p+".forest");}
 template<size_t N> static double dot(const float*w,const array<float,N>&x){double v=0;for(size_t i=0;i<N;i++)v+=w[i]*x[i];return v;}
 array<double,E> predict(const array<float,F>&x,int r,int s)const{array<double,E>y{};int ns=0;for(int j=0;j<7;j++)ns+=x[129+j]>.5f;
 for(int k=0;k<E;k++){double source=0;for(int j=0;j<7;j++)if(x[129+j]>.5f)source+=dot(entry[5+j][s][k],x);
  y[k]=.20*dot(entry[0][s][k],x)+.45*dot(entry[r][s][k],x)+.35*(ns?source/ns:dot(entry[r][s][k],x));}if(!forest.trees[s].empty()){auto v=forest.eval(x,s);for(int k=0;k<E;k++)y[k]=.25*y[k]+.75*v[k];}for(int k:{1,2,3,4,6,11})y[k]=clip(y[k],0,1);return y;}
 array<double,O> predictHold(const array<float,H>&x,int r,int s)const{array<double,O>y{};for(int k=0;k<O;k++)y[k]=.35*dot(hold[0][s][k],x)+.65*dot(hold[r][s][k],x);return y;}
};
struct Actual {I t;int s;double net;};
struct Virtual {I t;double residual[2],adverse[2];};
struct Pending {I d;Path path;double pred[2];int selectedSide=-1;bool admitted=false;};
struct Books{
 deque<Actual> actual;deque<Virtual> virt;deque<Pending> pending;double actualSum[2]{},err[2]{},bad[2]{};int actualN[2]{};size_t mature=0,correct=0,admittedN=0,admittedCorrect=0;double bestPeak=0,chosenPeak=0;
 void expire(I t){while(!actual.empty()&&actual.front().t<t-TTL){auto z=actual.front();actual.pop_front();actualSum[z.s]-=z.net;--actualN[z.s];}while(!virt.empty()&&virt.front().t<t-TTL){auto z=virt.front();virt.pop_front();for(int s=0;s<2;s++){err[s]-=z.residual[s];bad[s]-=z.adverse[s];}}}
 void observe(Q q){expire(q.t);for(auto&p:pending){if(!p.path.active){if(q.t-p.d<=2000)p.path.begin(q);else p.path.valid=false;continue;}if(q.t-p.path.fill.t<=30000)p.path.add(q);}
  while(!pending.empty()){auto&p=pending.front();if(!p.path.active){if(!p.path.valid||q.t-p.d>TTL){pending.pop_front();continue;}break;}if(q.t-p.path.fill.t<=30000)break;
   if(p.path.ready()&&q.t-p.path.last<=2000&&q.t-p.d<=TTL){Virtual z{};z.t=p.path.fill.t;for(int s=0;s<2;s++){z.residual[s]=clip(p.path.target[s]-p.pred[s],-5,5);z.adverse[s]=p.path.minv[s]<-3&&p.path.target[s]<1.5;err[s]+=z.residual[s];bad[s]+=z.adverse[s];}virt.push_back(z);++mature;if(p.selectedSide>=0){int s=p.selectedSide;correct+=p.path.target[s]>=p.path.target[1-s];bestPeak+=max(p.path.target[0],p.path.target[1]);chosenPeak+=p.path.target[s];if(p.admitted){++admittedN;admittedCorrect+=p.path.target[s]>=p.path.target[1-s];}}}
   pending.pop_front();
  }
 }
 void addActual(I t,int s,double net){actual.push_back({t,s,net});actualSum[s]+=net;++actualN[s];}
};
struct Position {Q fill{};I decision=0,lastCheck=0,peakTime=0;int side=-1,reg=0,profile=1;double predicted=0,expectedPayoff=0,otherPayoff=0,peak=-1e9,trough=1e9;array<float,F> x{};bool exit=false;const char*reason="";};
struct Stats {size_t quote=0,offers=0,selected=0,blocked=0,entries=0,closed=0,wins=0,losses=0,buy=0,sell=0,expired=0,teacher_n=0,correct=0,ready=0;double net=0,profit=0,loss=0,dd=0,high=100000,bal=100000,teacher_peak=0,chosen_peak=0;};
void replay(Tape&t,const string&model,const string&out,size_t limit,double gate,double lossweight){
 Models mdl(model);Market m;Books books;Position pos;Stats z;ofstream tr(out+".trades.csv");if(!tr)throw runtime_error("trade output");tr<<"decision_ms,entry_ms,exit_ms,side,entry_price,exit_price,net_usd,mfe,mae,reason,profile,predicted_peak,expected_payoff,other_expected_payoff\n";
 bool pending=false;int side=-1,r=0,profile=1;I decision=0,cooldown=0;double expected=0,chosenPayoff=0,oppositePayoff=0;array<float,F>x{};auto*q=t.q;
 // Evaluation-only list: append predictions and score strictly after the quote stream.
 
 auto begin=chrono::steady_clock::now();
 for(size_t i=0;i<limit;i++){Q now=q[i];m.advance(now);books.observe(now);++z.quote;
  if(pos.side>=0&&pos.exit){double n=pnl(pos.side,pos.fill,now);pos.peak=max(pos.peak,n);pos.trough=min(pos.trough,n);z.net+=n;z.bal+=n;z.closed++;if(n>0){z.wins++;z.profit+=n;}else{z.losses++;z.loss+=n;}books.addActual(now.t,pos.side,n);tr<<pos.decision<<','<<pos.fill.t<<','<<now.t<<','<<(pos.side?"SELL":"BUY")<<','<<(pos.side?pos.fill.b:pos.fill.a)*.01<<','<<(pos.side?now.a:now.b)*.01<<','<<n<<','<<pos.peak<<','<<pos.trough<<','<<pos.reason<<','<<pos.profile<<','<<pos.predicted<<','<<pos.expectedPayoff<<','<<pos.otherPayoff<<'\n';if(z.bal<z.high-1000)cooldown=now.t+TTL;pos=Position{};}
  if(pending){pending=false;if(now.t-decision<=2000&&pos.side<0){pos.fill=now;pos.side=side;pos.reg=r;pos.profile=profile;pos.decision=decision;pos.x=x;pos.predicted=expected;pos.expectedPayoff=chosenPayoff;pos.otherPayoff=oppositePayoff;pos.peakTime=now.t;z.entries++;if(side)z.sell++;else z.buy++;}else ++z.expired;}
  if(pos.side>=0){double mark=pnl(pos.side,pos.fill,now);if(mark>pos.peak){pos.peak=mark;pos.peakTime=now.t;}pos.trough=min(pos.trough,mark);double equity=z.bal+mark;z.high=max(z.high,equity);z.dd=max(z.dd,z.high-equity);I age=now.t-pos.fill.t;
   // Hard risk + profit-trail observe each quote; conditional hold heads run only at decision frontier.
   const auto &pr=profiles[pos.profile];double trail=max(pr.trail,pr.trailfrac*pos.peak);
   if(mark<=-pr.stop||age>=pr.deadline||equity<95000){pos.exit=true;pos.reason=age>=pr.deadline?"profile_horizon":"account_or_adverse_guard";}
   else if(pos.peak>=pr.activation&&mark<=pos.peak-trail){pos.exit=true;pos.reason="adaptive_trail";}
   else if(age>=3000&&now.t-pos.lastCheck>=300){
    pos.lastCheck=now.t;I oldIndex=m.w[2].l;while(oldIndex<m.i&&m.at(oldIndex).q.t<pos.fill.t)++oldIndex;Q old=m.at(oldIndex).q;double vel=pnl(pos.side,pos.fill,now)-pnl(pos.side,pos.fill,old),fast=pos.side?-.01*(now.a-m.at(max(m.base,m.i-1)).q.a):.01*(now.b-m.at(max(m.base,m.i-1)).q.b);
    auto hx=holdfeat(pos.side,pos.fill,now,pos.peak,pos.trough,vel,fast,now.a-now.b,abs(mid(now)-mid(old))/(1+m.i-oldIndex),(now.t-pos.peakTime)*.001,pos.x);
    auto h=mdl.predictHold(hx,pos.reg,pos.side);double upside=max(0.,h[0]),down=max(0.,h[1]);double recover=clip(h[2],0,1),up=clip(h[3],0,1);
    // Separate side/regime head weights; path-sensitive early exit, profit exit, extension.
    if(mark<0&&age>=5000&&recover<.27&&up<.45&&down>upside+.35&&h[4]<-.20){pos.exit=true;pos.reason="destructive_early_exit";}
    else if(mark>0&&age>=10000&&h[4]<-.10&&((upside<.35&&up<.52)||(age>=15000&&down>upside*1.35&&up<.49))){pos.exit=true;pos.reason="profit_exit";}
    else if(age>=30000&&mark<=0&&recover<.35&&upside<down&&h[4]<-.15){pos.exit=true;pos.reason="failed_recovery";}
    else if(age>=45000&&upside<.8&&up<.52&&h[4]<0){pos.exit=true;pos.reason="weak_continuation";}
   }
  }else{z.high=max(z.high,z.bal);z.dd=max(z.dd,z.high-z.bal);}
  if(!m.events)continue;++z.offers;x=m.features();r=regime(x);
  auto b=mdl.predict(x,r,0),s=mdl.predict(x,r,1);array<double,E> y[2]={b,s};
  double score[2]{},quality[2]{},payoff[2]{};int policies[2]{};
  for(int k=0;k<2;k++){
   // Maximum Profit heavy; Maximum Loss bounded correction; Actual only realized.
   double adapt=books.err[k]/(books.virt.size()+12.),actual=books.actualSum[k]/(books.actualN[k]+8.);
   policies[k]=int(max_element(y[k].begin()+8,y[k].begin()+11)-(y[k].begin()+8));
   payoff[k]=y[k][8+policies[k]];
   // Maximum Profit forecasts executable payoff in addition to the 15–30s upper surface.
   quality[k]=payoff[k]+.12*y[k][0]+.12*y[k][1]+.10*y[k][2]+.08*y[k][3]+.04*adapt+.05*clip(actual,-2,2);
   score[k]=quality[k]+.15*(y[k][4]-.5)+.03*y[k][7]-lossweight*clip(.5*y[k][6]+.08*y[k][5]+.2*books.bad[k]/(books.virt.size()+12.),0,1.5);
  }
  side=score[1]>score[0]?1:0;profile=policies[side];books.pending.push_back({now.t,Path{}, {b[0],s[0]},side});++z.ready;
  if(pos.side>=0||pending){++z.blocked;continue;}if(now.t<cooldown||z.bal<95000||payoff[side]<gate){continue;}
  ++z.selected;pending=true;books.pending.back().admitted=true;decision=now.t;expected=y[side][0];chosenPayoff=payoff[side];oppositePayoff=payoff[1-side]; // no future lookup for execution
 }
 tr.flush();if(!tr)throw runtime_error("trade write failed");
 double sec=chrono::duration<double>(chrono::steady_clock::now()-begin).count();
 // Streaming teacher score is measured only after the entire horizon is received. 
 z.teacher_n=books.mature;z.correct=books.correct;z.teacher_peak=books.bestPeak;z.chosen_peak=books.chosenPeak;double evsec=0;
 cout<<"{\"quotes\":"<<z.quote<<",\"offers\":"<<z.offers<<",\"selected\":"<<z.selected<<",\"blocked_by_position\":"<<z.blocked<<",\"entries\":"<<z.entries<<",\"closed\":"<<z.closed<<",\"wins\":"<<z.wins<<",\"losses\":"<<z.losses<<",\"buy\":"<<z.buy<<",\"sell\":"<<z.sell<<",\"expired_entries\":"<<z.expired<<",\"open_at_end\":"<<(pos.side>=0)<<",\"net\":"<<z.net<<",\"gross_profit\":"<<z.profit<<",\"gross_loss\":"<<z.loss<<",\"max_drawdown\":"<<z.dd<<",\"balance\":"<<z.bal<<",\"virtual_maturities\":"<<books.mature<<",\"shadow_n\":"<<z.teacher_n<<",\"admitted_shadow_n\":"<<books.admittedN<<",\"admitted_shadow_correct\":"<<books.admittedCorrect<<",\"shadow_correct\":"<<z.correct<<",\"shadow_best_peak_sum\":"<<z.teacher_peak<<",\"shadow_chosen_peak_sum\":"<<z.chosen_peak<<",\"runtime_s\":"<<sec<<",\"qps\":"<<limit/sec<<",\"shadow_eval_s\":"<<evsec<<"}\n";
}
int main(int argc,char**argv){try{if(argc<4)throw runtime_error("extract TAPE PREFIX [limit] | replay TAPE MODEL PREFIX [limit] [gate] [lossweight]");Tape t(argv[2]);string mode=argv[1];if(mode=="extract"){size_t n=argc>4?min(t.n,size_t(stoull(argv[4]))):t.n;extract(t,argv[3],n);}else if(mode=="replay"){if(argc<5)throw runtime_error("replay args");size_t n=argc>5?min(t.n,size_t(stoull(argv[5]))):t.n;replay(t,argv[3],argv[4],n,argc>6?stod(argv[6]):.2,argc>7?stod(argv[7]):.15);}else throw runtime_error("invalid mode");}catch(exception&e){cerr<<e.what()<<'\n';return 1;}}
