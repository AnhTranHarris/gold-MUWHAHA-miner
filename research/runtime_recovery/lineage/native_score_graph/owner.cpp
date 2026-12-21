// Native source event inference owner. Immutable parameter bank, one event-local
// shared V5 basis, directly bound model heads and the inherited finite window.
// No Python callbacks on these normal connected inference boundaries.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <map>
#include <stdexcept>
#include <vector>
#include <cstdio>
#include "../source_heads/packet.cpp"
#include "../shared_evidence_plane/density.cpp"
namespace {
using I64=int64_t;
template<class T> T clip(T x,T a,T b){return std::min(b,std::max(a,x));}
template<class T> T clean0(T x){return std::isfinite(x)?x:T(0);}
double sigmoid(double x){return 1./(1.+std::exp(-clip(x,-40.,40.)));}
// The startup pack owns these immutable, contiguous buffers for the replay.
struct Slot{const void* data;size_t size;int kind;};
std::map<int,Slot> slots;
template<class T>const T* param(int k,size_t n,int kind){const auto&v=slots.at(k);if(v.size!=n||v.kind!=kind)throw std::logic_error("model shape or dtype");return static_cast<const T*>(v.data);}
const double* D(int k,size_t n){return param<double>(k,n,1);}
const float* F(int k,size_t n){return param<float>(k,n,0);}
const int32_t* I(int k,size_t n){return param<int32_t>(k,n,2);}
using Tree=int(*)(int,const void*,double*);
using GemvF=void(*)(int,int,I64,I64,float,const float*,I64,const float*,I64,float,float*,I64);
using GemvD=void(*)(int,int,I64,I64,double,const double*,I64,const double*,I64,double,double*,I64);
using DotF=float(*)(I64,const float*,I64,const float*,I64);
using DotD=double(*)(I64,const double*,I64,const double*,I64);
Tree tree=nullptr;GemvF gemvf=nullptr;GemvD gemvd=nullptr;DotF dotf=nullptr;DotD dotd=nullptr;
using WindowBegin=int(*)(void*,int,I64,I64,I64);
using WindowSeal=int(*)(void*,int,I64,I64);
using WindowAdd=int(*)(void*,int,I64,I64,int,const double*,const double*,int);
using WindowRead=int(*)(void*,int,I64,int,const double*,double*);
using WindowPreview=int(*)(void*,int,I64,I64,int,const double*,double*);
void* window=nullptr;WindowBegin begin=nullptr;WindowSeal seal=nullptr;WindowAdd add=nullptr;WindowRead read=nullptr;WindowPreview preview=nullptr;
bool configured=false;
uint64_t counts[12]={}; // V5, local, transition, V6, V7, V8, V10, static reuse, teachers, trees, memberships, failures
// The bank is configured once per replay. Preserve the original dtype and
// row-major versus transposed weight operand, sharing the resident BLAS.
void mul(const float*x,const float*w,int n,int m,float*out,bool output_major=false){
 if(m==1){out[0]=dotf(n,x,1,w,1);return;}
 if(output_major)gemvf(101,111,m,n,1,w,n,x,1,0,out,1);
 else gemvf(101,112,n,m,1,w,m,x,1,0,out,1);
}
void mul(const double*x,const double*w,int n,int m,double*out,bool output_major=false){
 if(m==1){out[0]=dotd(n,x,1,w,1);return;}
 if(output_major)gemvd(101,111,m,n,1,w,n,x,1,0,out,1);
 else gemvd(101,112,n,m,1,w,m,x,1,0,out,1);
}
double predict(int handle,const float*x){
 double y=0;if(handle<0||!tree(handle,x,&y)||!std::isfinite(y))throw std::logic_error("resident tree rejected");++counts[9];return y;
}
template<class T>void scale(const T*x,const T*mu,const T*sd,int n,T limit,T*out){
 for(int i=0;i<n;i++)out[i]=clip(T((x[i]-mu[i])/sd[i]),-limit,limit);
}
// V7/V8 ridge: model-specific column selection, scaler and coefficient
// layout; only identical common source coordinates are shared.
void ridge(int base,const float*x,int n,int m,float*out){
 const auto*col=I(base,n);const auto*mu=F(base+1,n);const auto*sd=F(base+2,n);
 float z[3*389];for(int i=0;i<n;i++){float t=clip((x[col[i]]-mu[i])/sd[i],-5.f,5.f);z[i]=t;z[n+i]=std::tanh(t);z[2*n+i]=std::min(t*t,9.f);}
 mul(z,F(base+3,3*n*m),3*n,m,out,true);const auto*b=F(base+4,m);for(int k=0;k<m;k++)out[k]+=b[k];
}
template<class T>int cluster(const T*x,const T*c,int n,int k){
 // Distances to distinct frozen centers; tie in original ordinal order.
 int idx=0;double best=std::numeric_limits<double>::infinity();
 for(int j=0;j<k;j++){double v=0;for(int i=0;i<n;i++){double d=double(x[i])-c[j*n+i];v+=d*d;}if(v<best){idx=j;best=v;}}
 return idx;
}
struct Common{std::array<double,30> raw{};double basis[19]{},scaled[19]{},prob=0;bool ready=false;} common;
void authority(const double*r,bool fresh=false){
 if(!fresh&&common.ready&&!std::memcmp(r,common.raw.data(),30*sizeof(double))){++counts[7];return;}
 std::copy_n(r,30,common.raw.data());v5_basis_pack(r,common.basis);
 scale(common.basis,D(10,19),D(11,19),19,6.,common.scaled);
 common.prob=sigmoid(dotd(19,common.scaled,1,D(12,19),1)+D(13,1)[0]);common.ready=true;
}
int vol(const double*r){auto*c=D(14,2);return int(r[21]>=c[0])+int(r[21]>=c[1]);}
int trend(const double*r){double c=D(15,1)[0];return r[22]<-c?0:r[22]>c?2:1;}
void verify_out(const double*a,int n){for(int i=0;i<n;i++)if(!std::isfinite(a[i]))throw std::logic_error("nonfinite native source output");}
int receive(int type,I64 dt,int d,int n,const I64*meta,const double*pred,const int32_t*label){
 if(n<0||!meta||(!pred&&n)||(!label&&n))throw std::logic_error("source evidence ABI");
 I64 prev=meta[0],prior=meta[1];if(prior<0||prior>n)throw std::logic_error("source evidence order");
 int mode=begin(window,type,d,dt,prev);if(mode<1||mode>3||(mode!=1&&n))throw std::logic_error("native finite frontier");
 if(mode!=1)return mode;
 auto issue=[&](int k,I64 now){
  const I64*m=meta+2+3*k;const auto*y=label+12*k;const double*p=pred+k*(type==0?20:5);
  if(m[1]+32000>now)throw std::logic_error("unreceived teacher");
  bool valid=y[11]&&m[1]-m[0]<=2000;double target[4]{};int g=0;
  if(type==0){valid&=((y[1]>0)!=(y[6]>0));target[0]=y[6]>0;g=int(p[19]);}
  else{g=int(p[0]);for(int s=0;s<2;s++){const int32_t*a=y+5*s;double a1=std::tanh(a[1]/100.),a2=std::tanh(a[2]/100.),a4=std::tanh(a[4]/100.);target[2*s]=.35*(a[1]>0)+.25*(a[2]>0)+.25*a2+.15*a4;target[2*s+1]=.6*a1+.4*a2;}}
  if(!add(window,type,now,m[1],g,p+(type==1),target,valid))throw std::logic_error("finite teacher rejected");++counts[8];
 };
 for(int k=0;k<prior;k++)issue(k,prev);
 if(!seal(window,type,d,dt))throw std::logic_error("finite frontier seal");
 for(int k=int(prior);k<n;k++)issue(k,dt);
 return mode;
}
void adaptive(int type,I64 dt,int d,int mode,int g,const double*p,double*out){
 const int ok=mode==2?preview(window,type,d,dt,g,p,out):read(window,type,dt,g,p,out);
 if(!ok)throw std::logic_error("finite adaptive read");
}
struct Row{I64 dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};static_assert(sizeof(Row)==112);
}
extern "C" int score_put(int id,int kind,const void*p,int n){
 try{if(configured||id<0||!p||n<=0||slots.count(id)||kind<0||kind>2)return 0;slots.emplace(id,Slot{p,size_t(n),kind});return 1;}catch(...){return 0;}
}
extern "C" int score_bind(void*t,void*sf,void*df,void*sd,void*dd,void*h,void*b,void*s,void*a,void*r,void*p){
 if(configured||!t||!sf||!df||!sd||!dd||!h||!b||!s||!a||!r||!p)return 0;
 tree=reinterpret_cast<Tree>(t);gemvf=reinterpret_cast<GemvF>(sf);gemvd=reinterpret_cast<GemvD>(df);dotf=reinterpret_cast<DotF>(sd);dotd=reinterpret_cast<DotD>(dd);
 window=h;begin=reinterpret_cast<WindowBegin>(b);seal=reinterpret_cast<WindowSeal>(s);add=reinterpret_cast<WindowAdd>(a);read=reinterpret_cast<WindowRead>(r);preview=reinterpret_cast<WindowPreview>(p);configured=true;return 1;
}
extern "C" uint64_t score_work(int k){return k>=0&&k<12?counts[k]:0;}
#define GUARD_START try{if(!configured||!out)return 0;
#define GUARD_END }catch(const std::exception&e){++counts[11];std::fprintf(stderr,"NATIVE_SCORE_ERROR %s: %s\n",__func__,e.what());return 0;}catch(...){++counts[11];return 0;}
extern "C" int score_v5(I64 dt,int d,const float*x,const float*seq,const float*v,int n,const I64*m,const double*pred,const int32_t*y,double*out){
 GUARD_START
 int mode=receive(0,dt,d,n,m,pred,y);float X[342];v5_sequence_pack(x,seq,I(1,132),X);
 double r[30];const auto*trees=I(3,5);for(int k=0;k<5;k++)r[k]=predict(trees[k],X);
 auto*p=v+131;r[5]=.2f*p[14]+.3f*p[15]+.5f*p[16];for(int k=0;k<2;k++)r[6+k]=.15f*p[7*k]+.25f*p[2+7*k]+.35f*p[3+7*k]+.25f*p[4+7*k];
 const auto*diff=I(2,13);for(int k=0;k<13;k++)r[8+k]=v[149+2*diff[k]]-v[148+2*diff[k]];
 float e[4];for(int k=0;k<4;k++)e[k]=std::expm1(std::min(x[66+k],25.f));
 r[21]=std::log1p(std::sqrt(e[0]+e[1]+e[2]+e[3]));r[22]=clip((x[144]+x[145])/(1.f+std::exp(x[158]/2.f)),-4.f,4.f);
 int hour=int((dt/3600000)%24);double ang=hour*3.14159265358979323846/12.;r[23]=std::sin(ang);r[24]=std::cos(ang);r[25]=x[225];r[26]=x[72];r[27]=x[73];r[28]=x[226];r[29]=hour;
 authority(r,true);double c[8],inter[103],pr[19];
 scale(r+21,D(16,8),D(17,8),8,5.,c);v5_context_owner(common.scaled,c,inter);
 double pctx=sigmoid(dotd(103,inter,1,D(18,103),1)+D(19,1)[0]);
 const auto*ew=D(20,19);const auto*eb=D(21,19);for(int j=0;j<19;j++)pr[j]=sigmoid(common.basis[j]*ew[j]+eb[j]);
 int g=(hour/4)*9+3*vol(r)+trend(r);double pad;adaptive(0,dt,d,mode,g,pr,&pad);
 double pp[]={double(g),common.prob,pctx,pad};v5_authority_owner(X,r,common.basis,pr,pp,D(22,48),out);verify_out(out,492);++counts[0];return 1;
 GUARD_END
}
extern "C" int score_local(I64 dt,int d,const double*r,const double*seq,int n,const I64*m,const double*unused,const double*pred,const int32_t*y,double*out){
 GUARD_START
 int mode=receive(1,dt,d,n,m,pred,y);authority(r);
 double feat[105],X[106];std::copy_n(common.basis,19,feat);std::copy_n(r+21,8,feat+19);auto*col=I(30,78);for(int i=0;i<78;i++)feat[27+i]=seq[col[i]];
 X[0]=1;scale(feat,D(31,105),D(32,105),105,5.,X+1);int g=cluster(X+1,D(33,32*105),105,32);
 double p[14];p[0]=g;mul(X,D(34,106*4),106,4,p+1);mul(X,D(35,32*106*4)+g*106*4,106,4,p+5);adaptive(1,dt,d,mode,g,p+5,p+9);p[13]=common.prob;
 v5_local_owner(X,r,p,D(36,4),out);verify_out(out,129);++counts[1];return 1;
 GUARD_END
}
extern "C" int score_transition(const double*r,I64 dt,I64 tt,const float*x,int k,double*out){
 GUARD_START
 if(k<0||k>2||tt<dt)throw std::logic_error("transition clock");
 // Exact inherited basis order: parent direction, 13 disparities, 5
 // sequence heads, 2 opportunities, 8 context values, 105 clock metrics, delay.
 int b=100+10*k,j=0;out[j++]=clean0(r[5]);for(int i=8;i<21;i++)out[j++]=clean0(r[i]);for(int i=0;i<5;i++)out[j++]=clean0(r[i]);for(int i=6;i<8;i++)out[j++]=clean0(r[i]);for(int i=21;i<29;i++)out[j++]=clean0(r[i]);for(int i=0;i<105;i++)out[j++]=clean0(double(x[i]));out[j++]=std::log1p(double(tt-dt));if(j!=135)throw std::logic_error("transition width");
 double z[135],p[4];scale(out,D(b,135),D(b+1,135),135,6.,z);mul(z,D(b+2,135*4),135,4,p);auto*bb=D(b+3,4);for(int i=0;i<4;i++)out[135+i]=p[i]=sigmoid(p[i]+bb[i]);
 int old=r[5]>.5,dir=.6*p[0]+.4*p[1]>.5,econ=p[3]>p[2];double op=r[6+old],joint=.6*op+.4*p[2+dir];
 double pairs[]={double(old),op,double(dir),op,double(econ),op,double(dir),joint};std::copy_n(pairs,8,out+139);const auto*th=D(b+4,16);for(int i=0;i<4;i++)for(int t=0;t<4;t++)out[147+4*i+t]=pairs[2*i+1]>=th[4*i+t];verify_out(out,163);++counts[2];return 1;
 GUARD_END
}
extern "C" int score_v6(const double*pack,const float*x,const float*d,double*out){
 GUARD_START
 const double*r=pack+210;float q[210],features[389],z[1168],stream[54];for(int i=0;i<210;i++)q[i]=float(pack[i]);v6_feature_pack(r,x,q,d,features);int j=0;
 auto push=[&](double a){stream[j++]=float(clip(clean0(a),-1.,1.));};
 push(2*r[5]-1);for(int i=0;i<3;i++)push(2*r[i]-1);push(r[7]-r[6]);for(int i:{0,1,2,6,9,10,11})push(std::tanh(r[8+i]));
 const double sc[]={8,2,1,1,20,1,1,5};for(int i=0;i<8;i++)push(std::tanh(r[21+i]/sc[i]));
 for(int i:{0,1,6,7,12,13,76,77,80,81,130,131,134,135,166,167})push(std::tanh(d[i]));
 for(int a:{0,35,175})for(int b:{0,3,5,6,8,11})push(q[a+b]);if(j!=54)throw std::logic_error("stream width");
 z[0]=1;scale(features,F(200,389),F(201,389),389,5.f,z+1);for(int i=0;i<389;i++){float t=z[1+i];z[390+i]=std::tanh(t);z[779+i]=std::min(t*t,9.f);}
 float aa[4],vv[2];mul(z,F(202,1168*2),1168,2,aa);mul(z,F(203,1168*2),1168,2,aa+2);mul(z,F(204,1168),1168,1,vv);mul(z,F(205,1168),1168,1,vv+1);
 authority(r);int g[]={vol(r),trend(r),cluster(z+1,F(206,64*110),110,64)};
 if(!v6_score_owner(r,features,stream,aa,vv,&common.prob,g,out))throw std::logic_error("V6 group");verify_out(out,460);++counts[3];return 1;
 GUARD_END
}
extern "C" int score_v7(const double*r,const double*v6,const float*geo,double*out){
 GUARD_START
 float x[278],o[64],p[14]={},z[128];v7_feature_pack(r,v6,geo,x);for(int i=0;i<64;i++)o[i]=float(v6[460+i]);
 int s=int(o[40]>=0?o[40]:o[41]>0),bs=int(o[32]>=0?o[32]:o[33]>0);if(s<0||s>1||bs<0||bs>1)throw std::logic_error("V7 side");
 for(int k=0;k<2;k++){float t[2];ridge(300+20*k,x,214,2,t);p[k]=clip(t[0],.01f,.99f);p[2+k]=t[1];ridge(305+20*k,x,214,1,t);p[4+k]=clip(t[0],.01f,.99f);}
 ridge(310+20*s,x,278,2,p+6);
 const auto*trees=I(350,8);for(int k=0;k<2;k++)p[8+k]=float(predict(trees[2*s+k],x));
 const int order[]={10,6,14,11};for(int k=0;k<4;k++)p[10+k]=o[4*order[k]+1];
 const auto*col=I(351,128);const auto*mu=F(352,128);const auto*sd=F(353,128);for(int i=0;i<128;i++)z[i]=clip((x[col[i]]-mu[i])/sd[i],-5.f,5.f);
 const auto*cent=F(354,96*128);float dist[96];int ids[96];for(int k=0;k<96;k++){double d=0;for(int i=0;i<128;i++){double q=double(z[i])-cent[k*128+i];d+=q*q;}dist[k]=float(d);ids[k]=k;}
 std::partial_sort(ids,ids+4,ids+96,[&](int a,int b){return dist[a]<dist[b]||(dist[a]==dist[b]&&a<b);});float mn=dist[ids[0]],mean=(dist[ids[0]]+dist[ids[1]]+dist[ids[2]]+dist[ids[3]])*.25f,ww[4],sum=0;
 for(int k=0;k<4;k++){ww[k]=std::exp(-(dist[ids[k]]-mn)/std::max(1.f,mean*.15f));sum+=ww[k];}for(float&w:ww)w/=sum;
 double loc[12]={};const auto*mass=D(355,96*12);for(int k=0;k<4;k++)for(int j=0;j<12;j++)loc[j]+=mass[12*ids[k]+j]*ww[k];
 double tr[2]={predict(trees[4+2*bs],x),predict(trees[5+2*bs],x)};
 v7_score_owner(x,p,loc,D(356,12),tr,o,ids,ww,out);verify_out(out,314);++counts[4];++counts[10];return 1;
 GUARD_END
}
extern "C" int score_v8(int m,const double*v6,const double*v7,const float*geo,double*out){
 GUARD_START
 if(m<1||m>9)throw std::logic_error("V8 authorized family");
 float X[374],pp[12],parents[96];v8_feature_pack(v6,v7,geo,I(400,96),X);for(int i=0;i<12;i++)pp[i]=float(v6[443+i]);for(int i=0;i<96;i++)parents[i]=float(v7[314+i]);
 for(int mode=0;mode<2;mode++){int b=1000+(mode*9+m-1)*100;const float*x=X+187*mode,*par=parents+4*(12*mode+3);int s=int(par[0]>=0?par[0]:par[1]>0);if(s<0||s>1)throw std::logic_error("V8 side");
  float pred[12]={},rob[4];double z[447],rob64[4],q[2]={},th1[2]={};float t[187];for(int i=0;i<187;i++)t[i]=std::tanh(x[i]);z[0]=1;for(int i=0;i<187;i++){z[1+i]=t[i];z[188+i]=t[i]*t[i];}for(int i=0;i<72;i++)z[375+i]=t[i]*t[170];
  if(m>1){ridge(b+10+20*s,x,168,3,pred);ridge(b+15+20*s,x,187,3,pred+3);for(int k=0;k<2;k++){ridge(b+20+20*k,x,169,2,pred+6+2*k);ridge(b+25+20*k,x,169,1,pred+10+k);}for(int i:{0,1,3,4})pred[i]=clip(pred[i],0.f,1.f);}
  mul(z,D(b+s,447*4),447,4,rob64);for(int i=0;i<4;i++)rob[i]=float(rob64[i]);
  const double*th=th1;if(m>1){double a[8];mul(z,D(b+2,447*8),447,8,a);for(int k=0;k<2;k++)q[k]=.50*clip(a[4*k],0.,1.)+.30*clip(a[4*k+2],0.,1.)+.10*std::tanh(a[4*k+1])+.10*std::tanh(a[4*k+3]);th=D(b+3,2);}
  if(!v8_score_owner(x,pred,rob,par,pp+1,q,th,&m,out+211*mode))throw std::logic_error("V8 packet");
 }out[422]=m;out[423]=m>1;verify_out(out,424);++counts[5];return 1;
 GUARD_END
}
extern "C" int score_v10(int m,int n,const Row*r,const float*parent,const double*X,const double*V9,const float*g,double*out){
 GUARD_START
 if(m<1||m>9||n<1)throw std::logic_error("V10 family/input");
 float den[4],inputs[356],z[786],treep[3],raw[50],ranks[4];double th[38],p[4];if(!density_tail(r,112,n,den))throw std::logic_error("V10 density");
 v10_basis_input(X,g,V9,den,inputs);for(float&v:inputs)v=std::tanh(v);v10_basis_pack(inputs,z);
 treep[0]=m==1?.87f:float(predict(I(5000+m,1)[0],g+60));for(int i=0;i<4;i++)p[i]=parent[4*(n-1)+i];
 for(int mode=0;mode<2;mode++){int b=5100+(mode*9+m-1)*10;float*a=z+393*mode,*v=raw+25*mode;
  mul(a,F(b,393*19),393,19,v);mul(a,F(b+1,393*4),393,4,v+19);mul(a,F(b+2,393*2),393,2,v+23);mul(a,F(b+3,393*2),393,2,ranks+2*mode);for(int k=0;k<2;k++)ranks[2*mode+k]=std::tanh(ranks[2*mode+k]);
  int s=int(p[2*mode]>=0?p[2*mode]:p[2*mode+1]>0);if(s<0||s>1)throw std::logic_error("V10 side");
  float xx[212];std::copy_n(a+1,178,xx);std::copy_n(g+60,34,xx+178);treep[1+mode]=m==1?0.f:float(predict(I(b+5,2)[s],xx));std::copy_n(D(b+4,19),19,th+19*mode);
 }
 if(!v10_score_owner(z,raw,ranks,r[n-1].p+1,g,den,p,treep,th,out))throw std::logic_error("V10 packet");verify_out(out,640);verify_out(out+659,544);verify_out(out+1222,2);++counts[6];return 1;
 GUARD_END
}
