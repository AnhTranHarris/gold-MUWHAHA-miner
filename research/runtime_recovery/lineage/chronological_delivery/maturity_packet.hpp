#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <type_traits>
namespace tl_chrono {
struct MaturityPacket {
 std::array<float,24> r1{};
 std::array<int32_t,2> meta{};
 std::array<int32_t,12> v4{};
 std::array<float,4> exec{};
 std::array<int32_t,4> exits{};
 // Actual ledger V1 only, double precision: preserve absolute ordinals at >2^24.
 std::array<double,24> v1{};std::array<int64_t,5> v1meta{};
};
// Zero-copy received prefix. Both directional R1 labels, V4 horizons and
// independent R3 timer/target exits share one chronological payoff traversal.
// No persistent cache, no retrospective lookup, no post-frontier reads.
template<class Q> MaturityPacket scan(const Q*q,int n,int f,const float*x,bool full,bool actual_v1=false){
 if(!q||f<0||f>=n)throw std::logic_error("maturity packet input");
 MaturityPacket out;out.r1.fill(std::numeric_limits<float>::quiet_NaN());
 out.exec.fill(std::numeric_limits<float>::quiet_NaN());out.exits.fill(-1);out.v4.fill(-100000);
 out.v4[10]=out.v4[11]=0;
 int64_t end=q[f].t+30000,gap=0;int j=f+1,last=f;bool done15=false;
 float run[2]={0,0};
 double v1run[2]={0,0};int64_t witness=-1,v1gap=0;
 if(actual_v1)out.v1.fill(std::numeric_limits<double>::quiet_NaN());
 int timer=n,target=10;
 auto mark=[&](int k,int side){return side?q[f].b-q[k].a-2:q[k].b-q[f].a-2;};
 if(full&&x){
  float value=(x[213]+x[218])/2.0f;if(std::isnan(value))value=10;
  if(value>=float(INT32_MAX)||!std::isfinite(value))throw std::logic_error("R3 target out of range");
  target=int(std::max(10.f,value));
  timer=int(std::lower_bound(q+f,q+n,q[f].t+28000,[](const Q&a,int64_t t){return a.t<t;})-q);
  for(int s=0;s<2;s++)if(timer<n){out.exits[2*s]=timer;out.exec[2*s]=float(mark(timer,s));}
 }
 for(;j<n&&q[j].t<=end;j++){
  gap=std::max(gap,q[j].t-q[j-1].t);
  int64_t dt=q[j].t-q[f].t;
  if(actual_v1&&witness<0){v1gap=gap;if(dt>=30000)witness=j;}
  if(!done15&&dt>15000){out.v4[10]=gap<=2000&&last>f;done15=true;}
  int64_t dwell=std::max<int64_t>(0,std::min(end,j+1<n?q[j+1].t:q[j].t)-q[j].t);
  for(int s=0;s<2;s++){
   int v=mark(j,s);auto*z=out.v4.data()+5*s;
   z[1]=std::max(z[1],v);if(dt<=15000){z[0]=std::max(z[0],v);z[3]=v;}if(dt>=15000)z[2]=std::max(z[2],v);z[4]=v;
   if(actual_v1){
    double m=v;double*y=out.v1.data()+12*s;
    if(j==f+1){y[0]=y[3]=m;y[1]=j;y[2]=dt;y[4]=std::min(double(q[f].b-q[f].a-2),m);y[5]=-1;y[6]=y[7]=y[8]=y[9]=y[11]=0;}
    if(m>y[0]){y[0]=m;y[1]=j;y[2]=dt;y[4]=std::min(double(q[f].b-q[f].a-2),std::min(y[3],m));}
    y[3]=std::min(y[3],m);y[11]=std::max(y[11],y[0]-m);
    if(m>0){if(y[5]<0)y[5]=dt;y[7]++;y[6]+=dwell;if(j==f+1||y[10]<=0)y[8]++;v1run[s]+=dwell;y[9]=std::max(y[9],v1run[s]);}
    else v1run[s]=0;
    y[10]=m;
   }
   if(!full)continue;
   auto*y=out.r1.data()+12*s;float m=float(v);
   if(j==f+1){y[0]=y[3]=m;y[1]=float(j);y[2]=float(dt);y[4]=std::min(float(q[f].b-q[f].a-2),m);y[5]=-1;y[6]=y[7]=y[8]=y[9]=y[11]=0;}
   if(m>y[0]){y[0]=m;y[1]=float(j);y[2]=float(dt);y[4]=std::min(float(q[f].b-q[f].a-2),std::min(y[3],m));}
   y[3]=std::min(y[3],m);y[11]=std::max(y[11],y[0]-m);
   if(m>0){if(y[5]<0)y[5]=float(dt);y[7]++;y[6]+=dwell;float prev=j==f+1?-1:y[10];if(prev<=0)y[8]++;}
   y[10]=m;if(v>0){run[s]+=dwell;y[9]=std::max(y[9],run[s]);}else run[s]=0;
   if(x&&j<timer&&j+1<n&&out.exits[2*s+1]<0&&v>=target){out.exits[2*s+1]=j+1;out.exec[2*s+1]=float(mark(j+1,s));}
  }last=j;
 }
 if(j<n){gap=std::max(gap,q[j].t-q[j-1].t);out.v4[11]=gap<=2000&&last>f;if(!done15)out.v4[10]=gap<=2000&&last>f&&q[j].t>q[f].t+15000;}
 out.meta={int(j<n&&j>f+1),int32_t(std::min<int64_t>(INT32_MAX,gap))};
 if(actual_v1){if(witness<0){v1gap=gap;if(j<n)witness=j;}out.v1meta={j-f-1,int(witness>=0),v1gap,int(j>f+1&&witness>=0&&v1gap<=2000),witness};}
 if(full&&x)for(int s=0;s<2;s++)if(out.exits[2*s+1]<0){out.exits[2*s+1]=out.exits[2*s];out.exec[2*s+1]=out.exec[2*s];}
 return out;
}
// Exact scalar ledger grading, only once both actual and virtual are mature.
inline bool v1_grade(int side,int64_t cash,int64_t ms,int64_t es,int64_t exit,const double*z,const int64_t*m,double*out){
 if(side<0||side>1)return false;
 double nan=std::numeric_limits<double>::quiet_NaN(), b=z[0],s=z[12];std::fill_n(out,11,nan);
 bool valid=std::isfinite(b)&&std::isfinite(s)&&m[1]==1&&exit>=0;
 bool comp=valid&&es-ms>=0&&es-ms<=30000;out[5]=comp;out[10]=m[3];
 if(!valid)return true;
 out[0]=std::max(b,s);out[1]=std::max(0.,out[0]);out[2]=side?s:b;out[3]=side?b:s;out[4]=out[0]-out[2];
 if(comp){out[6]=out[2]-cash;out[7]=out[0]-cash;out[8]=out[1]-cash;if(out[6]<0)return false;}
 if((b>0)!=(s>0))out[9]=side?s>0:b>0;
 return true;
}
template<class T,size_t N>bool same(const std::array<T,N>&a,const std::array<T,N>&b){for(size_t i=0;i<N;i++)if(a[i]!=b[i]&&!(std::is_floating_point<T>::value&&std::isnan(a[i])&&std::isnan(b[i])))return false;return true;}
}
