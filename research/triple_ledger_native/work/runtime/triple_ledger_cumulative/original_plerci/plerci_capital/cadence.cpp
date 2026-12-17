#include <algorithm>
#include <cmath>
#include <cstdint>
struct Q{int64_t t;int32_t b,a;};
// Input ordinal is the last observable quote. No future index or end time enters inference.
extern "C" void cadence(const Q*q,const int*idx,const int8_t*s,int n,float*out){
 const int W[]={500,3000,7000,30000};
 for(int i=0;i<n;++i){int j=idx[i];auto*x=out+38LL*i;double mid=(q[j].a+q[j].b)*.005;int64_t now=q[j].t;
 x[0]=s[i];x[1]=(q[j].a-q[j].b)*.01;x[2]=mid;x[3]=j?std::min(60.,(now-q[j-1].t)*.001):0.;double phase=(now%86400000)/86400000.*6.28318530718;x[4]=std::sin(phase);x[5]=std::cos(phase);
 for(int k=0;k<4;++k){int l=j;int64_t largest=0;double sq=0,ss=0,sp=0,hi=mid,lo=mid;int gaps=0;while(l>0&&q[l-1].t>=now-W[k]){double p=(q[l-1].a+q[l-1].b)*.005;double step=(q[l].a+q[l].b)*.005-p;ss+=std::abs(step);sq+=step*step;sp+=(q[l].a-q[l].b)*.01;hi=std::max(hi,p);lo=std::min(lo,p);auto dt=q[l].t-q[l-1].t;largest=std::max(largest,dt);gaps+=dt>500;--l;}double count=std::max(1,j-l);double d=(mid-(q[l].a+q[l].b)*.005)*(s[i]?-1:1);float*z=x+6+8*k;z[0]=j-l;z[1]=largest*.001;z[2]=gaps/count;z[3]=sp/count;z[4]=std::sqrt(sq/count);z[5]=hi-lo;z[6]=d;z[7]=ss>0?d/ss:0;}
 }
}
