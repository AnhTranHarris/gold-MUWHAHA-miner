#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
struct Q{int64_t t;int32_t b,a;};
static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
// Label only. For each event, grade immediate and all later possible requests at each latency;
// strict coverage through deadline plus witness, exclude all censored surfaces from fitting.
extern "C" void reserve(const Q*q,int n,const int*f,const int8_t*s,const int*i,const int*o,int N,float*Y,int8_t*K){
 for(int k=0;k<N;k++){int a=f[i[k]],b=a+o[k],side=s[i[k]];int64_t deadline=q[a].t+30000;int end=b;while(end+1<n&&q[end+1].t<=deadline&&q[end+1].t-q[end].t<=2000)++end;
 if(end+1>=n||q[end+1].t<=deadline||q[end+1].t-q[end].t>2000)continue;
 float *y=Y+12*k;bool all=true;for(int l=0;l<3;l++){int delay=l==0?0:l==1?250:1000;int e=b+1;while(e<=end&&q[e].t<q[b].t+delay)++e;if(e>end){all=false;break;}int now=cash(q,a,e,side),hi=now,lo=now;int cursor=e;for(int r=b+1;r<end&&q[r].t-q[a].t<=29000;r++){cursor=std::max(cursor,r+1);while(cursor<=end&&q[cursor].t<q[r].t+delay)++cursor;if(cursor>end)break;int v=cash(q,a,cursor,side);hi=std::max(hi,v);lo=std::min(lo,v);}y[l]=(hi-now)/100.f;y[l+3]=(now-lo)/100.f;y[l+6]=now/100.f;y[l+9]=hi/100.f;}
 K[k]=all;
 }
}
// observed prefix morphology on physical time and intrinsic price-travel clocks.
extern "C" void shape(const Q*q,int n,const int*f,const int8_t*s,const int*i,const int*o,int N,float*X){
 for(int k=0;k<N;k++){int a=f[i[k]],b=a+o[k],side=s[i[k]];double travel=0;for(int j=a+1;j<=b;j++)travel+=std::abs(double(q[j].a+q[j].b-q[j-1].a-q[j-1].b))*.5;double scale=std::max(25.,travel);double run=0;int p=0;float*x=X+k*16;for(int j=a;j<=b;j++){if(j>a)run+=std::abs(double(q[j].a+q[j].b-q[j-1].a-q[j-1].b))*.5;while(p<8&&run>=travel*(p+1)/8.){x[8+p]=cash(q,a,j,side)/scale;++p;}}while(p<8){x[8+p]=cash(q,a,b,side)/scale;++p;}int j=a;for(int h=0;h<8;h++){int64_t t=q[a].t+(q[b].t-q[a].t)*(h+1)/8;while(j<b&&q[j+1].t<=t)++j;x[h]=cash(q,a,j,side)/scale;}}
}
