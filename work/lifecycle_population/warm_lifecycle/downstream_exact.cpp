#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
struct Q{int64_t t;int32_t b,a;};
// Original same-quote HFT prefix arithmetic, advanced only over new ticks.
extern "C" int tl_prefix(const Q*q,int k,int n,double*path,double*var,int32_t*start){
 if(!q||!path||!var||!start||k<1||n<k)return 0;
 for(int j=k;j<n;++j){
  double p=(double(q[j-1].b)+q[j-1].a)*.005,m=(double(q[j].b)+q[j].a)*.005;
  double d=m-p;path[j]=path[j-1]+std::abs(d);var[j]=var[j-1]+d*d;
  start[j]=std::max(start[j-1],q[j].t-q[j-1].t>2000?j:0);
 }
 return 1;
}
// Both independent BUY and SELL heads retain their original directional
// arithmetic. Only side-invariant original geometry is computed once.
extern "C" int tl_cadence_pair(const Q*q,int j,float*out){
 if(!q||!out||j<0)return 0;
 const int W[]={500,3000,7000,30000};float*x=out;float*y=out+38;
 double mid=(q[j].a+q[j].b)*.005;int64_t now=q[j].t;
 x[0]=0;y[0]=1;x[1]=(q[j].a-q[j].b)*.01;x[2]=mid;x[3]=j?std::min(60.,(now-q[j-1].t)*.001):0.;
 double phase=(now%86400000)/86400000.*6.28318530718;x[4]=std::sin(phase);x[5]=std::cos(phase);
 std::memcpy(y+1,x+1,5*sizeof(float));
 for(int k=0;k<4;++k){
  int l=j;int64_t largest=0;double sq=0,ss=0,sp=0,hi=mid,lo=mid;int gaps=0;
  while(l>0&&q[l-1].t>=now-W[k]){
   double p=(q[l-1].a+q[l-1].b)*.005;double step=(q[l].a+q[l].b)*.005-p;
   ss+=std::abs(step);sq+=step*step;sp+=(q[l].a-q[l].b)*.01;hi=std::max(hi,p);lo=std::min(lo,p);
   auto dt=q[l].t-q[l-1].t;largest=std::max(largest,dt);gaps+=dt>500;--l;
  }
  double count=std::max(1,j-l);double base=mid-(q[l].a+q[l].b)*.005;
  float*z=x+6+8*k;float*w=y+6+8*k;
  z[0]=j-l;z[1]=largest*.001;z[2]=gaps/count;z[3]=sp/count;z[4]=std::sqrt(sq/count);z[5]=hi-lo;
  std::memcpy(w,z,6*sizeof(float));
  double db=base*1,ds=base*-1;z[6]=db;z[7]=ss>0?db/ss:0;w[6]=ds;w[7]=ss>0?ds/ss:0;
 }
 return 1;
}
