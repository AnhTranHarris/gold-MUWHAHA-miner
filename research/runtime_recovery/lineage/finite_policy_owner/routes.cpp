// Cooperative persistent V9/V10/V11 policy owner. No sliding-prefix replay.
// Frozen scores, thresholds and independent reservation authorities preserved.
#include "time_cells.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <stdexcept>
#include <vector>
#include <unordered_map>
#include <memory>
using namespace std;
using tl_finite_policy::TimeCell;
struct Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};static_assert(sizeof(Row)==112);
using Row9=Row;
struct Score9{double sc[7],prob[2],p[2][3],s35;int sd[7],side;};
static Score9 scores9(const Row9&r,const int32_t*p,const double*z,int md){Score9 a{};int s=p[md]>=0?p[md]:(md?r.base_side:r.sel);a.side=s;double M[2],V[2],Q[2];for(int i=0;i<2;i++){const double*v=z+20*md+10*i;double surv[6];surv[0]=clamp(v[0],0.,1.);for(int j=1;j<6;j++)surv[j]=min(surv[j-1],clamp(v[j],0.,1.));double pers=clamp(v[7],0.,1.),margin=clamp(v[8],0.,1.),delay=clamp(v[9],0.,1.);M[i]=.35*surv[0]+.25*surv[2]+.15*surv[4]+.1*pers+.08*margin+.07*delay;V[i]=.4*surv[0]+.2*surv[3]+.2*tanh(v[6])+.1*pers+.1*delay;Q[i]=.4*surv[0]+.25*surv[2]+.15*surv[4]+.1*margin+.1*tanh(v[6]);a.prob[i]=surv[0];a.p[i][0]=surv[0];a.p[i][1]=surv[2];a.p[i][2]=margin;}
 double base=r.p[1+s],mix=.65*base+.35*M[s],df=V[1]-V[0];int o=abs(df)>.075?df>0:s;fill_n(a.sd,7,s);a.sd[4]=a.sd[5]=o;a.sc[0]=a.sc[2]=a.sc[3]=mix;a.sc[1]=.72*base+.28*V[s];a.sc[4]=a.sc[5]=.62*r.p[1+o]+.23*M[o]+.15*V[o];a.sc[6]=.82*base+.18*M[s];a.s35=.75*base+.25*Q[s];return a;}
static const float* at10(const float*z,int i,int mode,int k){return z+244*i+122*mode+8*k;}
static const float* at11(const float*z,int i,int mode){return z+32*i+16*mode;}
static int parent10(const float*p,int i,int mode){return int8_t(p[4*i+2*mode]);}
static int base10(const float*p,int i,int mode){int b=parent10(p,i,mode);return b>=0?b:p[4*i+2*mode+1]>0;}
static int parent11(const float*p,int i,int mode){return int8_t(p[10*i+5*mode+4]);}
static int base11(const float*p,int i,int mode){auto a=p+10*i+5*mode;int b=int8_t(a[0]);return b>=0?b:a[1]>0;}
// [nB,nS, rB0,rB1,rB2,rS0,rS1,rS2, virtual count, virtual residual].
using Cell=TimeCell<10>;
struct Pending{int f,s;int64_t t;double prob[2]{},pr[3]{};};
struct State{
 array<int64_t,3> slots{-1,-1,-1};
 array<unordered_map<int,Cell>,4> book;
 vector<Pending> pending;size_t cursor=0;
 double prior=0,ema=0;int64_t prev=-1,renew=-1;
 void compact(){if(cursor==pending.size()){pending.clear();cursor=0;}else if(cursor>=32){pending.erase(pending.begin(),pending.begin()+cursor);cursor=0;}}
};
struct Tx{
 State&s;array<int64_t,3> slots;size_t n,cursor;double prior,ema;int64_t prev,renew;vector<pair<Cell*,Cell>> undo;
 explicit Tx(State&x):s(x),slots(x.slots),n(x.pending.size()),cursor(x.cursor),prior(x.prior),ema(x.ema),prev(x.prev),renew(x.renew){}
 void save(Cell&c){undo.emplace_back(&c,c);}
 ~Tx(){s.slots=slots;s.pending.resize(n);s.cursor=cursor;s.prior=prior;s.ema=ema;s.prev=prev;s.renew=renew;for(auto i=undo.rbegin();i!=undo.rend();++i)*i->first=move(i->second);}
};
struct Trend{
 double ema=0,ema2=0;int64_t last=-1,renew=-1;
 Score9 score(const Row&r,const int32_t*p,const double*z,int mode){
  auto a=scores9(r,p,z,mode);double sc=a.sc[0];if(renew<0||r.dt-renew>tl_finite_policy::horizon){ema=ema2=sc;renew=r.dt;}
  else if(last>=0){float rel=.6*(sc-ema)+.4*(sc-ema2);a.sc[2]+=.30*rel;a.sc[3]+=.20*rel;double dt=r.dt-last,k=exp(-min(60.,dt/30000.)),k2=exp(-min(60.,dt/120000.));ema=k*ema+(1-k)*sc;ema2=k2*ema2+(1-k2)*sc;}last=r.dt;return a;
 }
};
static Cell& cell(State&s,int level,int code,Tx*u){if(code<0||code>=263)throw runtime_error("route context");auto&c=s.book[level][code];if(u)u->save(c);return c;}
static void free_slots(State&s,const Row&r,int&free,int&j){free=0;j=-1;for(int k=0;k<3;k++)if(s.slots[k]<r.dt){free++;if(j<0)j=k;}}
static int reserve(State&s,const Row&r,int side,int j,double sc,double th){if(j<0||sc<th)return -1;if(r.t-r.dt>2000){s.slots[j]=r.dt+2000;return -1;}s.slots[j]=r.t+30000;return side;}
static int find_row(const Row*r,int i,int f){auto p=lower_bound(r,r+i,f,[](const Row&a,int v){return a.f<v;});return p!=r+i&&p->f==f?int(p-r):-1;}
template<class F>static void mature(State&s,int i,const Row*r,F fn){
 const auto&now=r[i];while(s.cursor<s.pending.size()&&s.pending[s.cursor].t+32000<=now.dt){
  const auto p=s.pending[s.cursor++];if(p.t<now.dt-tl_finite_policy::horizon)continue;int j=find_row(r,i,p.f);
  if(j>=0&&r[j].valid&&r[j].t+32000<=now.dt)fn(p,j,r[j]);
 }
}
static void add9(State&s,int k,int i,const Row*r,const int32_t*path,const Score9&a,double th,int&decision,Tx*u){
 auto&z=r[i];bool adapt=k==5||k>=7;int levels=k>=7?2:1;
 if(adapt)mature(s,i,r,[&](const Pending&p,int j,const Row&w){
  int side=p.s,best=w.y[1]>w.y[0];for(int h=0;h<levels;h++){array<double,10>x{};x[side]=1;int a=2+3*side;
   if(k==5){x[a]=(w.y[side]>0)-p.prob[side];if(w.y[best]>0&&w.y[0]!=w.y[1]){x[8]=1;x[9]=2*best-1-(p.prob[1]-p.prob[0]);}}
   else{x[a]=(w.y[side]>0)-p.pr[0];x[a+1]=(w.y[side]>20)-p.pr[1];x[a+2]=path[8*j+4*side+2]/30000.-p.pr[2];if(w.y[best]>0&&w.y[0]!=w.y[1]){x[8]=1;x[9]=(2*best-1)*tanh(abs(double(w.y[1])-w.y[0])/100.);}}
   cell(s,h,w.g[h+1],u).add(z.dt,w.t,h?7200000.:1800000.,x);
  }
 });
 int free,j;free_slots(s,z,free,j);decision=-1;if(!free)return;
 double sc=k>=7?a.s35:a.sc[k];int side=k>=7?a.side:a.sd[k];if(k==3)sc-=.025*(3-free);
 if(k==5){auto&c=cell(s,0,z.g[1],u);c.age(z.dt,1800000.);auto&v=c.v;double a0=v[2]/(v[0]+40),a1=v[5]/(v[1]+40),d=a.prob[1]-a.prob[0]+.4*(a1-a0)+.08*v[9]/(v[8]+60);if(abs(d)>.12)side=d>0;sc+=.25*(side?a1:a0);}
 if(k>=7){double cor[2]{},vc=0;for(int h=0;h<2;h++){auto&c=cell(s,h,z.g[h+1],u);c.age(z.dt,h?7200000.:1800000.);auto&v=c.v;for(int j=0;j<2;j++)cor[j]+=.5*(.45*v[2+3*j]+.35*v[3+3*j]+.2*v[4+3*j])/(v[j]+45);vc+=.5*v[9]/(v[8]+75);}
  double d=.55*(a.p[1][0]-a.p[0][0])+.30*(a.p[1][1]-a.p[0][1])+.15*(a.p[1][2]-a.p[0][2])+.55*(cor[1]-cor[0])+.12*vc;if(k==8&&abs(d)>.09)side=d>0;sc+=.28*cor[side];}
 decision=reserve(s,z,side,j,sc,th);
 if(adapt&&decision>=0){Pending p{z.f,decision,z.t};copy_n(a.prob,2,p.prob);copy_n(a.p[decision],3,p.pr);s.pending.push_back(p);}
}
static int feed10(State&s,int i,const Row*r,const float*p,const float*z,int mode,int k,int type,double th,Tx*u){
 const auto&a=r[i];const float*x=at10(z,i,mode,k);int sd=k==14?int8_t(at10(z,i,mode,0)[120]):base10(p,i,mode);if(sd<0||sd>1)throw runtime_error("route10 side");
 if(s.renew>=0&&a.dt-s.renew>tl_finite_policy::horizon){s.prior=0;s.ema=0;s.prev=s.renew=-1;}
 int free,j0;free_slots(s,a,free,j0);
 if(type>=5)mature(s,i,r,[&](const Pending&p,int j,const Row&b){int side=p.s,best=b.y[1]>b.y[0];auto xj=at10(z,j,mode,k);for(int h=0;h<2;h++){array<double,10>v{};v[side]=1;v[2+3*side]=(b.y[side]>0)-xj[2+side];if(b.y[best]>0&&b.y[0]!=b.y[1]){v[8]=1;v[9]=(2*best-1)*tanh(abs(double(b.y[1])-b.y[0])/100.);}cell(s,h,b.g[h+1],u).add(a.dt,b.t,(h?7200000.:1800000.)/log(2.),v);}});
 double cor[2]{},vc=0.;if(type>=5)for(int h=0;h<2;h++){auto&c=cell(s,h,a.g[h+1],u);c.age(a.dt,(h?7200000.:1800000.)/log(2.));auto&v=c.v;for(int j=0;j<2;j++)cor[j]+=.5*v[2+3*j]/(v[j]+40);vc+=.5*v[9]/(v[8]+60);}
 double d=x[4]+.50*(cor[1]-cor[0])+.10*vc;if(type>=4&&abs(d)>.07)sd=d>0;
 double sc=x[sd];if(type==2||type==6){double congestion=(3-free)/3.;sc-=.13*congestion*max(0.,double(x[5])-(sc-.35)*1.5);}
 if(type==3||type==6){double now=x[sd];sc+=.05*x[6+sd]+.12*(now-s.prior);}
 if(type>=5)sc+=.28*cor[sd];
 if(s.renew<0||a.dt-s.renew>tl_finite_policy::horizon){s.prior=x[sd];s.ema=0;s.renew=a.dt;}else{double e=exp(-max(0.,double(a.dt-s.prev))/30000.);s.prior=e*s.prior+(1-e)*x[sd];s.ema=e*s.ema+(1-e)*(3-free)/3.;}s.prev=a.dt;
 int decision=type==7?(parent10(p,i,mode)>=0?sd:-1):reserve(s,a,sd,j0,sc,th);
 if(type>=5&&decision>=0)s.pending.push_back({a.f,decision,a.t});
 return decision;
}
static int feed11(State&s,int i,const Row*r,const float*p,const float*z,int mode,int k,double th,double flip,Tx*u){
 auto&a=r[i];auto x=at11(z,i,mode);int side=int8_t(x[3]);
 if(k>=2){
  mature(s,i,r,[&](const Pending&p,int j,const Row&b){int sd=p.s,best=b.y[1]>b.y[0];auto xj=at11(z,j,mode);
   for(int h=0;h<4;h++){int code=uint16_t(xj[12+h]);if(code>=256)throw runtime_error("route11 code");array<double,10>v{};v[sd]=1;v[2+3*sd]=(b.y[sd]>0)-xj[7+sd];v[3+3*sd]=asinh(b.y[sd]/100.)-xj[9+sd];if(b.y[best]>0&&b.y[0]!=b.y[1]){v[8]=1;v[9]=(2*best-1)*tanh(abs(double(b.y[1])-b.y[0])/100.);}cell(s,h,code,u).add(a.dt,b.t,(h<2?1800000.:7200000.)/log(2.),v);}
  });
  double w[2]{},v[2]{},vc=0.;for(int h=0;h<4;h++){int code=uint16_t(x[12+h]);if(code>=256)throw runtime_error("route11 code");auto&c=cell(s,h,code,u);c.age(a.dt,(h<2?1800000.:7200000.)/log(2.));auto&z=c.v;for(int j=0;j<2;j++){w[j]+=.25*z[2+3*j]/(z[j]+24.);v[j]+=.25*z[3+3*j]/(z[j]+24.);}vc+=.25*z[9]/(z[8]+40.);}
  side=base11(p,i,mode);double d=x[11]+.45*(w[1]-w[0])+.12*tanh(v[1]-v[0])+.12*vc;if((side==0?d:-d)>flip)side=1-side;
  int free,j;free_slots(s,a,free,j);int o=k==2?(parent11(p,i,mode)>=0?side:-1):reserve(s,a,side,j,x[5+side]+.12*w[side]+.03*tanh(v[side]),th);if(o>=0)s.pending.push_back({a.f,o,a.t});return o;
 }
 if(side<0||side>1||!isfinite(x[5+side]))throw runtime_error("route11 side");int free,j;free_slots(s,a,free,j);return reserve(s,a,side,j,x[5+side],th);
}
template<int N>struct Family {
 int month=0,lastf=-1;int64_t lastdt=-1,prune=-1;array<array<State,N>,2> states;Trend trends[2];
 void check(int m,int n,const Row*r){if(month!=m){for(auto&md:states)for(auto&s:md)s=State{};for(auto&z:trends)z=Trend{};month=m;lastf=-1;lastdt=prune=-1;}if(lastf>=r[n-1].f)throw runtime_error("committed route frontier reversal");}
 int start(int stable,const Row*r)const{return int(upper_bound(r,r+stable,lastf,[](int f,const Row&a){return f<a.f;})-r);}
 void finish(int stable,const Row*r,int ver){if(stable&&r[stable-1].f>lastf){lastf=r[stable-1].f;lastdt=r[stable-1].dt;}
  if(lastdt>=0&&lastdt>=prune){prune=lastdt+60000;for(auto&md:states)for(auto&s:md)for(int h=0;h<4;h++){auto&book=s.book[h];for(auto i=book.begin();i!=book.end();){double tau=ver==9?(h?7200000.:1800000.):(ver==11?(h<2?1800000.:7200000.):(h?7200000.:1800000.))/log(2.);i->second.age(lastdt,tau);if(!i->second.resident())i=book.erase(i);else ++i;}}}
 }
};
static thread_local Family<9> f9;static thread_local Family<15> f10;static thread_local Family<4> f11;
static thread_local double t9[10][2][9]{},t10[10][2][19]{},t11[10][2][16]{};
static thread_local bool loaded[3][10][2]{};
static thread_local uint64_t work[3]{},calls[3]{},commits[3]{},previews[3]{};
static constexpr int types10[]={0,1,2,3,4,5,6,7,5,0,4,0,5,5,0};
extern "C" int finite_threshold(int v,int m,int md,const double*t,int n){if(v<9||v>11||m<1||m>9||md<0||md>1||n!=(v==9?9:v==10?19:16))return 0;copy_n(t,n,v==9?t9[m][md]:v==10?t10[m][md]:t11[m][md]);loaded[v-9][m][md]=true;return 1;}
extern "C" uint64_t finite_work(int v,int kind){if(v<9||v>11)return 0;int i=v-9;return kind==0?work[i]:kind==1?calls[i]:kind==2?commits[i]:kind==3?previews[i]:0;}
static int stable_frontier(int v,int m,int n,const Row*r){
 if(m<1||m>9||n<=0||!loaded[v-9][m][0]||!loaded[v-9][m][1])throw runtime_error("source threshold binding");
 if(r[n-1].dt!=r[n-1].t||r[n-1].valid)throw runtime_error("unsealed proposal");
 if(r[n-1].dt-r[0].dt>120000)throw runtime_error("source packet age");
 for(int i=0;i<n-1;i++)if(r[i].f>=r[i+1].f||r[i].dt>r[i+1].dt||r[i].t>r[n-1].dt||r[i].dt>r[i].t)throw runtime_error("source chronology");
 ++calls[v-9];int stable=n-1;
 // The most recent filled row is speculative for a permissible one-quote
 // backstep. No irreversible policy or teacher state can see that future.
 if(stable&&r[stable-1].f==r[n-1].f-1)--stable;
 return stable;
}
static void count_work(int v,int start,int stable,int n){int k=v-9;commits[k]+=stable-start;previews[k]+=n-stable;work[k]+=n-start;}
extern "C" int finite9(int m,int n,const Row*r,const int32_t*p,const double*z,const int32_t*path,double*out){try{
 int stable=stable_frontier(9,m,n,r);f9.check(m,n,r);int start=f9.start(stable,r);count_work(9,start,stable,n);
 for(int md=0;md<2;md++){auto&tr=f9.trends[md];auto th=t9[m][md];int decision;
  for(int i=start;i<stable;i++){auto a=tr.score(r[i],p+2*i,z+40*i,md);if(m>1)for(int k=0;k<9;k++){auto&s=f9.states[md][k];add9(s,k,i,r,path,a,th[k],decision,nullptr);s.compact();}}
  Trend temp=tr;vector<Score9> sc;for(int i=stable;i<n;i++)sc.push_back(temp.score(r[i],p+2*i,z+40*i,md));auto&a=sc.back();double*q=out+39*md;copy_n(a.sc,7,q);q+=7;for(int x:a.sd)*q++=x;for(auto&s:a.p)for(double x:s)*q++=x;*q++=a.s35;for(int k=0;k<9;k++){double x=th[k];*q++=isnan(x)?0.:isinf(x)?copysign(numeric_limits<double>::max(),x):x;}
  for(int k=0;k<9;k++){if(m==1){*q++=p[2*(n-1)+md];continue;}auto&s=f9.states[md][k];Tx tx(s);for(int i=stable;i<n;i++)add9(s,k,i,r,path,sc[i-stable],th[k],decision,&tx);*q++=decision;}
 }
 f9.finish(stable,r,9);return 1;}catch(const exception&e){fprintf(stderr,"finite9: %s\n",e.what());return 0;}}
extern "C" int finite10(int m,int n,const Row*r,const float*p,const float*z,double*out){try{
 int stable=stable_frontier(10,m,n,r);f10.check(m,n,r);int start=f10.start(stable,r);count_work(10,start,stable,n);
 for(int md=0;md<2;md++){auto o=out+17*md;if(m==1){fill_n(o,17,parent10(p,n-1,md));continue;}
  for(int k=0;k<15;k++){auto&s=f10.states[md][k];auto threshold=t10[m][md][k==14?18:k];for(int i=start;i<stable;i++){feed10(s,i,r,p,z,md,k,types10[k],threshold,nullptr);s.compact();}Tx tx(s);int decision=-1;for(int i=stable;i<n;i++)decision=feed10(s,i,r,p,z,md,k,types10[k],threshold,&tx);o[k==14?16:k]=decision;}
  auto x=at10(z,n-1,md,0);o[14]=parent10(p,n-1,md)>=0?int8_t(x[120]):-1;o[15]=parent10(p,n-1,md)>=0?int8_t(x[121]):-1;
 }f10.finish(stable,r,10);return 1;}catch(const exception&e){fprintf(stderr,"finite10: %s\n",e.what());return 0;}}
extern "C" int finite11(int m,int n,const Row*r,const float*p,const float*z,double*out){try{
 int stable=stable_frontier(11,m,n,r);f11.check(m,n,r);int start=f11.start(stable,r);count_work(11,start,stable,n);
 for(int md=0;md<2;md++){auto o=out+9*md;if(m==1){fill_n(o,9,parent11(p,n-1,md));continue;}auto x=at11(z,n-1,md);for(int k=0;k<5;k++)o[k]=parent11(p,n-1,md)>=0?int8_t(x[k]):-1;
  for(int k=0;k<4;k++){auto&s=f11.states[md][k];double th=t11[m][md][10+k],flip=k<2?0:t11[m][md][12+k];for(int i=start;i<stable;i++){feed11(s,i,r,p,z,md,k,th,flip,nullptr);s.compact();}Tx tx(s);int decision=-1;for(int i=stable;i<n;i++)decision=feed11(s,i,r,p,z,md,k,th,flip,&tx);o[5+k]=decision;}
 }f11.finish(stable,r,11);return 1;}catch(const exception&e){fprintf(stderr,"finite11: %s\n",e.what());return 0;}}
