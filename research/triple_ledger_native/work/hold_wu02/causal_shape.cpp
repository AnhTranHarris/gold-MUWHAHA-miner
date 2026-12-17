#include <algorithm>
#include <cstdint>
#include <cmath>
#include <climits>
struct Q{int64_t t;int32_t b,a;};
constexpr int GAP=2000;
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
// causal compact shape summary for each [fill, side, anchor], no reads > j.
extern "C" void shape(const Q*q,int n,const int32_t*in,int k,float*out){
 for(int i=0;i<k;++i){const int*x=in+3*i;int f=x[0],s=x[1],j=x[2];float*o=out+20*i;
  int mark=cash(q,f,j,s),hi=INT32_MIN,lo=INT32_MAX;double path=0,neg=0;
  int v=cash(q,f,f,s),turns=0,prev=0;for(int z=f;z<=j;++z){int c=cash(q,f,z,s);hi=std::max(hi,c);lo=std::min(lo,c);int d=c-v;path+=std::abs(d);neg+=std::max(0,-d);if(d&&prev&&((d>0)!=(prev>0)))++turns;if(d)prev=d;v=c;}
  o[0]=mark/100.f;o[1]=hi/100.f;o[2]=lo/100.f;o[3]=(hi-mark)/100.f;o[4]=(mark-lo)/100.f;o[5]=(q[j].t-q[f].t)/1000.f;o[6]=path/100;o[7]=neg/100;o[8]=turns;o[9]=(q[j].a-q[j].b)/100.f;
  int ws[]={250,1000,3000,7000,14000};for(int k=0;k<5;++k){int a=j;while(a>0&&q[a-1].t>=q[j].t-ws[k]&&q[a].t-q[a-1].t<=GAP)--a;
   int m0=q[a].a+q[a].b,mt=q[j].a+q[j].b;double p=0;for(int u=a+1;u<=j;++u)p+=std::abs((q[u].a+q[u].b)-(q[u-1].a+q[u-1].b));
   o[10+2*k]=(s?m0-mt:mt-m0)/200.f;o[11+2*k]=p/200.;
  }
 }
}
