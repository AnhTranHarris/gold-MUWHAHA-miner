#include <cstdint>
#include <cmath>
#include <algorithm>
#include <climits>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int K=10,W=36,A[K]={0,1000,3000,5000,8000,12000,16000,20000,24000,28000};
constexpr int NA=INT_MIN;
// feature rows emitted only on an observed request quote; fills and outcomes separate
extern "C" void scan(const Q*q,int n,const int32_t*f,const int8_t*s,int N,float*x,int32_t*req,int32_t*fill,int32_t*mark,int32_t*meta){
 for(int i=0;i<N;i++){
  const int u=f[i],side=s[i];const int64_t t=q[u].t;auto p=[&](int j){return side?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};auto mid=[&](int j){return (q[j].a+q[j].b)*.5;};double sign=side?-1.:1.;
  int* M=meta+12LL*i;fill_n(M,12,NA);int h=p(u),l=h,peak=u,first=-1,cross=0,relose=0,last=u,stage=0,strict=1,guard2=-1,guard5=-1,firstgap=-1,oracle=NA;double area=0,absvar=0,posms=0;int pre30=lower_bound(q,q+u+1,t-30000,[](const Q&a,int64_t b){return a.t<b;})-q;int pre300=lower_bound(q,q+u+1,t-300000,[](const Q&a,int64_t b){return a.t<b;})-q;
  int j=u+1;for(;j<n&&q[j].t-t<=30000;j++){
   int v=p(j),prev=p(j-1);int64_t dt=q[j].t-q[j-1].t,age=q[j].t-t;if(dt>2000){strict=0;if(firstgap<0)firstgap=j;}
   if(v>h){h=v;peak=j;}l=min(l,v);oracle=max(oracle,v);if(first<0&&v>0)first=j;if(v>0&&prev<=0)cross++;if(v<=0&&prev>0)relose++;if(prev>0)posms+=dt;area+=prev*double(dt);absvar+=abs(v-prev);if(guard2<0&&v<=-200)guard2=j;if(guard5<0&&v<=-500)guard5=j;
   while(stage<K&&age>=A[stage]){
    auto k=10LL*i+stage;req[k]=j;int e=j+1;fill[k]=e<n&&q[e].t-t<=30000?e:-1;mark[k]=fill[k]>=0?p(e):NA;float*z=x+k*W;
    int a=lower_bound(q+u,q+j+1,q[j].t-250,[](const Q&a,int64_t b){return a.t<b;})-q;int b=lower_bound(q+u,q+j+1,q[j].t-1000,[](const Q&a,int64_t b){return a.t<b;})-q;int c=lower_bound(q+u,q+j+1,q[j].t-3000,[](const Q&a,int64_t b){return a.t<b;})-q;
    z[0]=age/1000.;z[1]=v/100.;z[2]=h/100.;z[3]=l/100.;z[4]=(h-v)/100.;z[5]=(q[j].t-q[peak].t)/1000.;z[6]=first<0?-1:(q[j].t-q[first].t)/1000.;z[7]=cross;z[8]=relose;z[9]=log1p(j-u);z[10]=posms/max(1.,double(age));z[11]=area/max(1.,double(age))/100.;z[12]=absvar/100.;z[13]=(q[j].a-q[j].b)/100.;z[14]=(q[u].a-q[u].b)/100.;z[15]=dt/1000.;z[16]=(v-p(a))/100.;z[17]=(v-p(b))/100.;z[18]=(v-p(c))/100.;z[19]=sign*(q[j].b-q[b].b)/100.;z[20]=sign*(q[j].a-q[b].a)/100.;z[21]=log1p(j-b);z[22]=sign*(mid(u)-mid(pre30))/100.;z[23]=sign*(mid(u)-mid(pre300))/100.;z[24]=log1p(u-pre30);z[25]=log1p(u-pre300);z[26]=sign*(mid(j)-mid(u))/100.;z[27]=v>0?2:first>=0?1:0;z[28]=side;z[29]=sin(6.283185307179586*double((t/1000)%86400)/86400.);z[30]=cos(6.283185307179586*double((t/1000)%86400)/86400.);z[31]=double(v-p(u))/(1+absvar);z[32]=(v-l)/100.;z[33]=double(h-v)/(1+max(0,h));z[34]=(t-q[pre30].t)/1000.;z[35]=(t-q[pre300].t)/1000.;stage++;
   }last=j;
  }
  if(j>=n||last==u||q[j].t-q[last].t>2000)strict=0;M[0]=strict;M[1]=oracle;M[2]=l;M[3]=first;M[4]=guard2;M[5]=guard5;M[6]=firstgap;M[7]=last;M[8]=j<n?j:-1;M[9]=h;M[10]=peak;M[11]=stage;
 }
}
