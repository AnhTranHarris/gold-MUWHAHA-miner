// Shared commit/preview transport for the original V10 and V11 policy families.
// Mathematical expressions follow original_v10/router.cpp and
// original_v11/router.cpp; no frozen weights or thresholds recalibrated.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <vector>
using namespace std;
struct Row {int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};
static_assert(sizeof(Row)==112);
struct Cell {
 int64_t last=-1;double n[2]{},w[2]{},u[2]{},vn=0,vr=0;
 void decay(int64_t t,double half){double e=last<0?1:exp2(-double(t-last)/half);for(int i=0;i<2;i++){n[i]*=e;w[i]*=e;u[i]*=e;}vn*=e;vr*=e;last=t;}
};
struct State {
 array<array<Cell,263>,4> book{};
 array<int64_t,3> slots{-1,-1,-1};
 vector<int8_t> selected;
 int cursor=0;double ema=0,prior=0;int64_t prev=0;
};
using Undo=vector<pair<Cell*,Cell>>;
struct Tx {
 State& s;array<int64_t,3> slots;int cursor;double ema,prior;int64_t prev;size_t n;Undo undo;
 Tx(State&z):s(z),slots(z.slots),cursor(z.cursor),ema(z.ema),prior(z.prior),prev(z.prev),n(z.selected.size()){}
 ~Tx(){s.slots=slots;s.cursor=cursor;s.ema=ema;s.prior=prior;s.prev=prev;s.selected.resize(n);for(auto it=undo.rbegin();it!=undo.rend();++it)*it->first=it->second;}
};
static void touch(Cell&c,Undo*u){if(u)u->emplace_back(&c,c);}
static int parent10(const float*p,int i,int mode){return int8_t(p[4*i+2*mode]);}
static int base10(const float*p,int i,int mode){int b=parent10(p,i,mode);return b>=0?b:p[4*i+2*mode+1]>0;}
static int parent11(const float*p,int i,int mode){return int8_t(p[10*i+5*mode+4]);}
static int base11(const float*p,int i,int mode){auto a=p+10*i+5*mode;int b=int8_t(a[0]);return b>=0?b:a[1]>0;}
static const float* at10(const float*z,int i,int mode,int k){return z+244*i+122*mode+8*k;}
static const float* at11(const float*z,int i,int mode){return z+32*i+16*mode;}
static int reserve(State&s,const Row&r,int side,int k,double sc,double th){
 if(k<0||sc<th)return -1;
 if(r.t-r.dt>2000){s.slots[k]=r.dt+2000;return -1;}
 s.slots[k]=r.t+30000;return side;
}
static int feed10(State&s,int i,const Row*r,const float*p,const float*z,int mode,int k,int type,double th,Undo*u=nullptr){
 auto&a=r[i];const float*x=at10(z,i,mode,k);int sd=k==14?int8_t(at10(z,i,mode,0)[120]):base10(p,i,mode);
 if(sd<0||sd>1)throw runtime_error("route10 side");
 int free=0,k0=-1;for(int k=0;k<3;k++)if(s.slots[k]<a.dt){free++;if(k0<0)k0=k;}
 if(type>=5)while(s.cursor<i&&r[s.cursor].t+32000<=a.dt){
  int j=s.cursor++,cside=s.selected[j];auto&b=r[j];auto xj=at10(z,j,mode,k);
  if(cside>=0&&b.valid){int best=b.y[1]>b.y[0];
   for(int h=0;h<2;h++){int g=b.g[h+1];if(g<0||g>=263)throw runtime_error("route10 group");auto&c=s.book[h][g];touch(c,u);c.decay(a.dt,h?7200000.:1800000.);c.n[cside]++;c.w[cside]+=(b.y[cside]>0)-xj[2+cside];if(b.y[best]>0&&b.y[0]!=b.y[1]){c.vn++;c.vr+=(2*best-1)*tanh(abs(double(b.y[1])-b.y[0])/100.);}}
  }
 }
 double cor[2]{},vc=0.;if(type>=5)for(int h=0;h<2;h++){int g=a.g[h+1];if(g<0||g>=263)throw runtime_error("route10 group");auto&c=s.book[h][g];touch(c,u);c.decay(a.dt,h?7200000.:1800000.);for(int j=0;j<2;j++)cor[j]+=.5*c.w[j]/(c.n[j]+40);vc+=.5*c.vr/(c.vn+60);}
 double d=x[4]+.50*(cor[1]-cor[0])+.10*vc;if(type>=4&&abs(d)>.07)sd=d>0;
 double sc=x[sd];if(type==2||type==6){double congestion=(3-free)/3.;sc-=.13*congestion*max(0.,double(x[5])-(sc-.35)*1.5);}
 if(type==3||type==6){double now=x[sd];sc+=.05*x[6+sd]+.12*(now-s.prior);}
 if(type>=5)sc+=.28*cor[sd];
 double e=exp(-max(0.,double(a.dt-(i?s.prev:a.dt)))/30000.);if(!i){s.prior=x[sd];s.ema=0.;}else{s.prior=e*s.prior+(1-e)*x[sd];s.ema=e*s.ema+(1-e)*(3-free)/3.;}s.prev=a.dt;
 int decision=type==7?(parent10(p,i,mode)>=0?sd:-1):reserve(s,a,sd,k0,sc,th);
 s.selected.push_back(decision);return decision;
}
static int feed11(State&s,int i,const Row*r,const float*p,const float*z,int mode,int k,double th,double flip,Undo*u=nullptr){
 auto&a=r[i];auto x=at11(z,i,mode);int side=int8_t(x[3]);
 if(k>=2){
  while(s.cursor<i&&r[s.cursor].t+32000<=a.dt){
   int j=s.cursor++,sd=s.selected[j];auto&b=r[j];auto xj=at11(z,j,mode);
   if(sd>=0&&b.valid){int best=b.y[1]>b.y[0];
    for(int h=0;h<4;h++){int code=uint16_t(xj[12+h]);if(code>=256)throw runtime_error("route11 code");auto&c=s.book[h][code];touch(c,u);c.decay(a.dt,h<2?1800000.:7200000.);c.n[sd]++;c.w[sd]+=(b.y[sd]>0)-xj[7+sd];c.u[sd]+=asinh(b.y[sd]/100.)-xj[9+sd];if(b.y[best]>0&&b.y[0]!=b.y[1]){c.vn++;c.vr+=(2*best-1)*tanh(abs(double(b.y[1])-b.y[0])/100.);}}
   }
  }
  double w[2]{},v[2]{},vc=0.;for(int h=0;h<4;h++){int code=uint16_t(x[12+h]);if(code>=256)throw runtime_error("route11 code");auto&c=s.book[h][code];touch(c,u);c.decay(a.dt,h<2?1800000.:7200000.);for(int j=0;j<2;j++){w[j]+=.25*c.w[j]/(c.n[j]+24.);v[j]+=.25*c.u[j]/(c.n[j]+24.);}vc+=.25*c.vr/(c.vn+40.);}
  side=base11(p,i,mode);double d=x[11]+.45*(w[1]-w[0])+.12*tanh(v[1]-v[0])+.12*vc;if((side==0?d:-d)>flip)side=1-side;
  if(k==2){int o=parent11(p,i,mode)>=0?side:-1;s.selected.push_back(o);return o;}
  int free=0;while(free<3&&s.slots[free]>=a.dt)free++;int o=reserve(s,a,side,free==3?-1:free,x[5+side]+.12*w[side]+.03*tanh(v[side]),th);s.selected.push_back(o);return o;
 }
 if(side<0||side>1||!isfinite(x[5+side]))throw runtime_error("route11 side");
 int free=0;while(free<3&&s.slots[free]>=a.dt)free++;int o=reserve(s,a,side,free==3?-1:free,x[5+side],th);s.selected.push_back(o);return o;
}
template<int N>struct Family {
 int month=-1,committed=0,lastf=-1;
 array<array<State,N>,2> states;
 void reset(int m){for(auto&md:states)for(auto&s:md)s=State{};month=m;committed=0;lastf=-1;}
 void check(int m,int n,const Row*r){if(month!=m||committed>n-1||(committed&&lastf!=r[committed-1].f))reset(m);}
};
static Family<15> f10;static Family<4> f11;
static double t10[10][2][19],t11[10][2][16];static const int typ10[]={0,1,2,3,4,5,6,7,5,0,4,0,5,5,0};
static uint64_t work[4]{};
extern "C" int plane_threshold(int v,int m,int mode,const double*x,int n){
 if(m<1||m>9||mode<0||mode>1||n!=(v==10?19:16))return 0;
 copy_n(x,n,v==10?t10[m][mode]:t11[m][mode]);return 1;
}
extern "C" uint64_t plane_route_work(int i){return i>=0&&i<4?work[i]:0;}
extern "C" int plane10(int m,int n,const Row*r,const float*p,const float*z,double*out){try{
 if(n<1)return 0;
 int i=n-1;if(m==1){for(int md=0;md<2;md++)fill_n(out+17*md,17,parent10(p,i,md));return 1;}
 f10.check(m,n,r);
 for(int j=f10.committed;j<i;j++){for(int md=0;md<2;md++)for(int k=0;k<15;k++)feed10(f10.states[md][k],j,r,p,z,md,k,typ10[k],t10[m][md][k==14?18:k]);++work[0];}
 if(i){f10.committed=i;f10.lastf=r[i-1].f;}
 for(int md=0;md<2;md++){auto o=out+17*md;for(int k=0;k<15;k++){auto&s=f10.states[md][k];Tx tx(s);o[k==14?16:k]=feed10(s,i,r,p,z,md,k,typ10[k],t10[m][md][k==14?18:k],&tx.undo);}auto x=at10(z,i,md,0);o[14]=parent10(p,i,md)>=0?int8_t(x[120]):-1;o[15]=parent10(p,i,md)>=0?int8_t(x[121]):-1;}++work[1];return 1;
 }catch(const exception&e){fprintf(stderr,"plane10: %s\n",e.what());return 0;}}
extern "C" int plane11(int m,int n,const Row*r,const float*p,const float*z,double*out){try{
 if(n<1)return 0;int i=n-1;if(m==1){for(int md=0;md<2;md++)fill_n(out+9*md,9,parent11(p,i,md));return 1;}
 f11.check(m,n,r);
 for(int j=f11.committed;j<i;j++){for(int md=0;md<2;md++)for(int k=0;k<4;k++)feed11(f11.states[md][k],j,r,p,z,md,k,t11[m][md][10+k],k<2?0:t11[m][md][12+k]);++work[2];}
 if(i){f11.committed=i;f11.lastf=r[i-1].f;}
 for(int md=0;md<2;md++){auto o=out+9*md;auto x=at11(z,i,md);for(int k=0;k<5;k++)o[k]=parent11(p,i,md)>=0?int8_t(x[k]):-1;for(int k=0;k<4;k++){auto&s=f11.states[md][k];Tx tx(s);o[5+k]=feed11(s,i,r,p,z,md,k,t11[m][md][10+k],k<2?0:t11[m][md][12+k],&tx.undo);}}++work[3];return 1;
 }catch(const exception&e){fprintf(stderr,"plane11: %s\n",e.what());return 0;}}
