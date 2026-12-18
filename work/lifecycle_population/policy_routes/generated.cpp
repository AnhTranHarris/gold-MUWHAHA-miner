#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
#include <deque>
#include <stdexcept>
#include <cstring>
struct Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};
struct Event{int64_t dt,t;int32_t f,valid,reason,native,y[2];};
static_assert(sizeof(Row)==112 && sizeof(Event)==40);
struct Inputs{
 const Row*r;const float*p,*a;int mode,kind,k;
 int base(int i)const{if(kind==10){if(k==14)return int8_t(a[244*i+122*mode+120]);auto b=int8_t(p[4*i+2*mode]);return b>=0?b:p[4*i+2*mode+1]>0;}
 auto b=p[10*i+5*mode];return b>=0?int8_t(b):p[10*i+5*mode+1]>0;}
 int parent(int i)const{return int8_t(kind==10?p[4*i+2*mode]:p[10*i+5*mode+4]);}
 const float*score(int i)const{return kind==10?a+244*i+122*mode+8*k:a+32*i+16*mode+5;}
 int dir(int i)const{return int8_t(a[32*i+16*mode+3]);}
 int code(int i,int h)const{return uint16_t(a[32*i+16*mode+12+h]);}
};
namespace v10 {
struct Cell{int64_t last=-1;double n[2]{},res[2]{},vn=0,vr=0;void decay(int64_t t,double h){double k=last<0?1.:exp2(-double(t-last)/h);for(int s=0;s<2;s++){n[s]*=k;res[s]*=k;}vn*=k;vr*=k;last=t;}};
// x columns: side scores 0,1; estimated win 2,3; signed sell advantage 4;
// learned competing-opportunity pressure 5; side-specific location advantage 6,7.
// labels are read ONLY for selected trades after fill+32s, and never for admission otherwise.
struct State{array<array<Cell,263>,2> mem{};int64_t slots[3]={-1,-1,-1};int j=0,count=0,done=0;double ema=0.,prior=0.;int64_t prev=0;deque<pair<int,int>> pending;};
int step(State*state,int n,const Inputs&in,double threshold,int type){
 if(n<=0||n!=state->done+1)return -10;auto&mem=state->mem;auto&slots=state->slots;auto&j=state->j;auto&count=state->count;auto&ema=state->ema;auto&prior=state->prior;auto&prev=state->prev;auto&pending=state->pending;int out=-1;if(!state->done)prev=in.r[0].dt;
 for(int i=state->done;i<n;i++){out=-1;const float*p=in.score(i);int s=in.base(i);if(s<0||s>1)return -1;int free=0,k0=-1;for(int k=0;k<3;k++)if(slots[k]<in.r[i].dt){free++;if(k0<0)k0=k;}
 if(type>=5){while(!pending.empty()&&in.r[pending.front().first].t+32000<=in.r[i].dt){j=pending.front().first;int a=pending.front().second;pending.pop_front();if(in.r[j].valid){int b=in.r[j].y[1]>in.r[j].y[0];for(int h=0;h<2;h++){int g=in.r[j].g[1+h];if(g<0||g>=263)return -2;auto&c=mem[h][g];c.decay(in.r[i].dt,h?7200000.:1800000.);c.n[a]++;c.res[a]+=(in.r[j].y[a]>0)-in.score(j)[2+a];if(in.r[j].y[b]>0&&in.r[j].y[0]!=in.r[j].y[1]){c.vn++;c.vr+=(2*b-1)*tanh(abs(double(in.r[j].y[1])-in.r[j].y[0])/100.);}}}}}
 double correction[2]={},vcor=0.;if(type>=5){for(int h=0;h<2;h++){int g=in.r[i].g[1+h];if(g<0||g>=263)return -2;auto&c=mem[h][g];c.decay(in.r[i].dt,h?7200000.:1800000.);for(int a=0;a<2;a++)correction[a]+=.5*c.res[a]/(c.n[a]+40);vcor+=.5*c.vr/(c.vn+60);}}
 double d=p[4]+.50*(correction[1]-correction[0])+.10*vcor;
 if(type>=4&&abs(d)>.07)s=d>0;
 double sc=p[s]; // recompute admission using the FINAL proposed side, never previous-side opportunity.
 if(type==2||type==6){double congestion=(3-free)/3.;sc-=.13*congestion*max(0.,double(p[5])-(sc-.35)*1.5);}
 if(type==3||type==6){double now=p[s];sc+=.05*p[6+s]+.12*(now-prior);}
 if(type>=5)sc+=.28*correction[s];
 double k=exp(-max(0.,double(in.r[i].dt-prev))/30000.);if(i==0){prior=p[s];ema=0.;}else{prior=k*prior+(1-k)*p[s];ema=k*ema+(1-k)*(3-free)/3.;}prev=in.r[i].dt;
 if(type==7){if(in.parent(i)>=0){out=s;count++;if(type>=5)pending.emplace_back(i,s);}continue;}
 if(free==0||sc<threshold)continue;
 if(in.r[i].t-in.r[i].dt>2000){slots[k0]=in.r[i].dt+2000;continue;}out=s;slots[k0]=in.r[i].t+30000;count++;if(type>=5)pending.emplace_back(i,s);
 }state->done=n;return out;}

}
namespace v11 {
struct Admission{array<int64_t,3> slot{-1,-1,-1};int done=0;};
int admission(Admission*state,int n,const Inputs&in,double threshold){
 if(n!=state->done+1)return -10;auto&slot=state->slot;int count=0;int8_t out[1];
 for(int i=state->done;i<n;i++){out[0]=-1;int s=in.dir(i);if(s<0||s>1||!isfinite(in.score(i)[s]))return -1;int k=0;while(k<3&&slot[k]>=in.r[i].dt)k++;if(k==3||in.score(i)[s]<threshold)continue;if(in.r[i].t-in.r[i].dt>2000){slot[k]=in.r[i].dt+2000;continue;}slot[k]=in.r[i].t+30000;out[0]=s;count++;}state->done=n;return out[0];
}
// A new online learner: hashed coarse trajectory cells, selected actual book + unique-positive perfect book.
// Fully matured observations only. Independent side residuals, never update from skipped probes.
struct Cell{int64_t last=-1;double n[2]{},w[2]{},u[2]{},vn=0,vr=0;void decay(int64_t t,double half){double e=last<0?1:exp2(-double(t-last)/half);for(int i=0;i<2;i++){n[i]*=e;w[i]*=e;u[i]*=e;}vn*=e;vr*=e;last=t;}};
struct State{array<array<Cell,256>,4> book{};array<int64_t,3> slot{-1,-1,-1};int j=0,count=0,done=0;deque<pair<int,int>> pending;};
int adaptive(State*state,int n,const Inputs&in,double threshold,double flip,int matched){
 if(n!=state->done+1)return -10;auto&book=state->book;auto&slot=state->slot;auto&j=state->j;auto&count=state->count;auto&pending=state->pending;int out=-1;
 for(int i=state->done;i<n;i++){out=-1;while(!pending.empty()&&in.r[pending.front().first].t+32000<=in.r[i].dt){j=pending.front().first;int s=pending.front().second;pending.pop_front();if(in.r[j].valid){int b=in.r[j].y[1]>in.r[j].y[0];for(int h=0;h<4;h++){auto&c=book[h][in.code(j,h)];c.decay(in.r[i].dt,h<2?1800000.:7200000.);c.n[s]++;c.w[s]+=(in.r[j].y[s]>0)-in.score(j)[2+s];c.u[s]+=asinh(in.r[j].y[s]/100.)-in.score(j)[4+s];if(in.r[j].y[b]>0&&in.r[j].y[0]!=in.r[j].y[1]){c.vn++;c.vr+=(2*b-1)*tanh(abs(double(in.r[j].y[1])-in.r[j].y[0])/100.);}}}}
 double w[2]{},u[2]{},v=0;for(int h=0;h<4;h++){auto&c=book[h][in.code(i,h)];c.decay(in.r[i].dt,h<2?1800000.:7200000.);for(int s=0;s<2;s++){w[s]+=.25*c.w[s]/(c.n[s]+24.);u[s]+=.25*c.u[s]/(c.n[s]+24.);}v+=.25*c.vr/(c.vn+40.);}
 int s=in.base(i);double d=in.score(i)[6]+.45*(w[1]-w[0])+.12*tanh(u[1]-u[0])+.12*v;if((s==0?d:-d)>flip)s=1-s;
 if(matched){if(in.parent(i)>=0){out=s;count++;pending.emplace_back(i,s);}continue;}int k=0;while(k<3&&slot[k]>=in.r[i].dt)k++;if(k==3||in.score(i)[s]+.12*w[s]+.03*tanh(u[s])<threshold)continue;if(in.r[i].t-in.r[i].dt>2000){slot[k]=in.r[i].dt+2000;continue;}slot[k]=in.r[i].t+30000;out=s;count++;pending.emplace_back(i,s);
 }state->done=n;return out;
}

}

struct Merge {
 array<int64_t,3> slot{-1,-1,-1}; double pressure=0;int64_t last=0;
 int step(int64_t dt,int64_t t,int s,float score,double th,bool native,int k,double penalty){
  double sc=score;
  if(k>=5){
   if(last)pressure*=exp(-max(0.,double(dt-last))/30000.);last=dt;
   if(native&&sc>=th)pressure+=1.;
   int j=-1,free=0;for(int u=0;u<3;u++)if(slot[u]<dt){if(j<0)j=u;free++;}
   if(!native)sc-=penalty*(3-free)/2.*min(1.,pressure/3.);
   if(j<0||sc<th)return -1;if(t-dt>2000){slot[j]=dt+2000;return -1;}slot[j]=t+30000;return s;
  }
  int j=0;while(j<3&&slot[j]>=dt)j++;if(j==3||sc<th)return -1;if(t-dt>2000){slot[j]=dt+2000;return -1;}slot[j]=t+30000;return s;
 }
};
struct B10 {array<array<v10::State,15>,2> lanes;};
struct B11 {array<array<v11::Admission,2>,2> admissions;array<array<v11::State,2>,2> adapt;};
struct BUnion {array<array<Merge,7>,2> lanes;int i=0,j=0;};
template<class State,class Call> int evaluate(State&st,int n,int committed,Call call){
 if(st.done>committed||committed>n-1)return -10;
 for(int i=st.done+1;i<=committed;i++){int v=call(st,i);if(v< -1)return v;}
 auto shadow=st;int v=-1;for(int i=committed+1;i<=n;i++){v=call(shadow,i);if(v< -1)return v;}return v;
}
extern "C" {
void* tl_create(int kind){if(kind==10)return new B10();if(kind==11)return new B11();if(kind==12)return new BUnion();return nullptr;}
void tl_free(void*h,int kind){if(kind==10)delete static_cast<B10*>(h);if(kind==11)delete static_cast<B11*>(h);if(kind==12)delete static_cast<BUnion*>(h);}
int tl_route10(void*h,int n,int committed,const Row*r,const float*p,const float*a,const double*th,double*out){
 const int types[15]={0,1,2,3,4,5,6,7,5,0,4,0,5,5,0};
 auto&b=*static_cast<B10*>(h);for(int m=0;m<2;m++){
  const double*t=th+19*m;Inputs in{r,p,a,m,10,0};double*o=out+17*m;
  for(int k=0;k<15;k++){in.k=k;int v=evaluate(b.lanes[m][k],n,committed,[&](auto&s,int q){return v10::step(&s,q,in,t[k==14?18:k],types[k]);});if(v< -1)return 0;o[k==14?16:k]=v;}
  const float*z=a+244*(n-1)+122*m;int parent=in.parent(n-1);o[14]=parent>=0?int8_t(z[120]):-1;o[15]=parent>=0?int8_t(z[121]):-1;
 }return 1;
}
int tl_route11(void*h,int n,int committed,const Row*r,const float*p,const float*a,const double*th,double*out){
 auto&b=*static_cast<B11*>(h);for(int m=0;m<2;m++){
  const double*t=th+16*m;Inputs in{r,p,a,m,11,0};double*o=out+9*m;const float*z=a+32*(n-1)+16*m;
  for(int k=0;k<5;k++)o[k]=in.parent(n-1)>=0?int8_t(z[k]):-1;
  for(int k=0;k<2;k++){int v=evaluate(b.admissions[m][k],n,committed,[&](auto&s,int q){return v11::admission(&s,q,in,t[10+k]);});if(v< -1)return 0;o[5+k]=v;}
  for(int k=0;k<2;k++){int v=evaluate(b.adapt[m][k],n,committed,[&](auto&s,int q){return v11::adaptive(&s,q,in,t[12+k],t[14+k],k==0);});if(v< -1)return 0;o[7+k]=v;}
 }return 1;
}
int tl_union(void*h,int n,int e,int cn,int ce,int kind,const Row*r,const Event*er,const float*p,const float*a,const double*th,const double*nth,int32_t*out){
 auto&b=*static_cast<BUnion*>(h);if(b.i>cn||b.j>ce||cn>n||ce>e||(kind==0?n==0:e==0))return 0;
 auto advance=[&](BUnion&s,int nn,int ne,int32_t*o){
  while(s.i<nn||s.j<ne){bool native=s.j==ne||(s.i<nn&&r[s.i].f<=er[s.j].f);int i=native?s.i++:s.j++;
   auto dt=native?r[i].dt:er[i].dt;auto t=native?r[i].t:er[i].t;
   for(int m=0;m<2;m++)for(int k=0;k<7;k++){int side;float sc;double threshold,penalty=k==6?th[12*m+11]:0;
    if(native){auto*z=p+8*i+4*m;side=int8_t(z[0]);if(side<0||side>1)throw runtime_error("native side");sc=z[2+side];threshold=k==0?INFINITY:nth[m];}
    else{auto*z=a+12*i+6*m;int j=k==3?2:k>=5?4:0;side=int8_t(z[j]);sc=z[j+1];int reason=er[i].reason;if(reason<1||reason>3)throw runtime_error("event reason");threshold=k<5?th[12*m+k]:th[12*m+5+3*(k-5)+reason-1];}
    int v=s.lanes[m][k].step(dt,t,side,sc,threshold,native,k,penalty);
    if(o&&native==(kind==0)&&i==(native?n-1:e-1))o[7*m+k]=v;
   }
  }
 };
 try{advance(b,cn,ce,nullptr);auto shadow=b;advance(shadow,n,e,out);return 1;}catch(...){return 0;}
}
}
