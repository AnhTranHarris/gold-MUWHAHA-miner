#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int A=10,F=32,Y=4; constexpr int age[A]={500,1000,2000,3000,5000,8000,12000,18000,24000,27000};constexpr int NA=-1000000000;
// Feature extraction reads quote prefixes only. Suffix outcome labels are isolated from inference.
extern "C" void scan(const Q*q,int n,const int32_t*f,const int8_t*s,int N,float*x,int32_t*o,int32_t*y,int labels){
 for(int i=0;i<N;i++){
  int u=f[i],sg=s[i]?-1:1, pre=max(0,u-1);int64_t t=q[u].t;
  auto mid=[&](int j){return sg*(q[j].b+q[j].a)*.5;};
  auto mark=[&](int j){return s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};
  auto opp=[&](int j){return s[i]?q[j].b-q[u].a-2:q[u].b-q[j].a-2;};
  int p5=pre,p30=pre;while(p5>0&&q[p5-1].t>=q[pre].t-5000&&q[p5].t-q[p5-1].t<=2000)--p5;while(p30>0&&q[p30-1].t>=q[pre].t-30000&&q[p30].t-q[p30-1].t<=2000)--p30;
  double l5=mid(pre),h5=l5,l30=l5,h30=l5,sum=0,travel=0;
  for(int j=p30;j<=pre;j++){double v=mid(j);l30=min(l30,v);h30=max(h30,v);if(j>=p5){l5=min(l5,v);h5=max(h5,v);sum+=v;if(j>p5)travel+=abs(v-mid(j-1));}}
  double anchor=sum/(pre-p5+1),sc=max({10.,double(q[u].a-q[u].b+2),h5-l5}),old=mid(u);auto norm=[&](double v){return float(tanh(v/sc));};
  int k=u,lo=mark(u),hi=lo,tr=u,pk=u,prevbreak=0,breaks=0,reclaims=0;int64_t below=0,deep=0,above=0,neg=0,run=0,maxrun=0;double path=0;int idx[A];fill(idx,idx+A,-1);int end=u;
  while(end+1<n&&q[end+1].t<=t+30000&&q[end+1].t-q[end].t<=2000)++end;
  bool complete=end+1<n&&q[end+1].t>=t+30000&&q[end+1].t-q[end].t<=2000;
  for(int a=0;a<A;a++){
   while(k<end&&q[k].t<t+age[a]){int j=k+1;int64_t dt=q[j].t-q[k].t;double z=mid(k);below+=(z<l5)*dt;deep+=(z<l30)*dt;above+=(z>h5)*dt;neg+=(mark(k)<=0)*dt;run=z<l5?run+dt:0;maxrun=max(maxrun,run);double m=mid(j);path+=abs(m-old);old=m;int br=m<l5;if(br&&!prevbreak)++breaks;if(!br&&prevbreak)++reclaims;prevbreak=br;int v=mark(j);if(v<lo){lo=v;tr=j;}if(v>hi){hi=v;pk=j;}k=j;}
   if(k<=u||q[k].t<t+age[a]||q[k].t>t+age[a]+1000)continue;
   idx[a]=k;o[i*A+a]=k-u;int v=mark(k);double el=max<int64_t>(1,q[k].t-t),m=mid(k);float*z=x+(i*A+a)*F;
   z[0]=el/30000.;z[1]=norm(v);z[2]=norm(lo);z[3]=norm(hi);z[4]=norm(v-lo);z[5]=norm(hi-v);z[6]=(v-lo)/double(max(1,hi-lo));z[7]=(q[k].t-q[tr].t)/30000.;z[8]=(q[k].t-q[pk].t)/30000.;z[9]=norm(m-mid(pre));z[10]=norm(m-l5);z[11]=norm(m-l30);z[12]=norm(m-anchor);z[13]=below/el;z[14]=deep/el;z[15]=above/el;z[16]=neg/el;z[17]=maxrun/el;z[18]=tanh(breaks/4.);z[19]=tanh(reclaims/4.);z[20]=(m-mid(u))/(path+1);z[21]=norm(mid(pre)-mid(p5));z[22]=norm(mid(pre)-mid(p30));z[23]=(mid(pre)-mid(p5))/(travel+1);z[24]=norm(q[k].a-q[k].b-(q[u].a-q[u].b));z[25]=tanh(log1p(sc/10));z[26]=norm(m-mid(tr));z[27]=norm(mid(pk)-m);z[28]=norm(v-lo)/max(.05,(q[k].t-q[tr].t)/1000.);z[29]=norm(hi-v)/max(.05,(q[k].t-q[pk].t)/1000.);z[30]=float(q[k].t-q[k-1].t)/2000.;z[31]=hi>0;
  }
  if(!labels||!complete)continue;int mx=NA,om=NA,mn=1000000000,j=end;
  for(int a=A-1;a>=0;a--){if(idx[a]<0)continue;for(;j>idx[a];--j){int v=mark(j);mx=max(mx,v);mn=min(mn,v);om=max(om,opp(j));}if(mx==NA)continue;int*zz=y+(i*A+a)*Y;zz[0]=mx;zz[1]=om;zz[2]=mn;zz[3]=mark(idx[a]);}
 }
}
