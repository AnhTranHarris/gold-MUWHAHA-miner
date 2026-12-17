#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int S=28,F=29,NA=-1000000000;
int lower(const Q*q,int n,int64_t t){return lower_bound(q,q+n,t,[](const Q&v,int64_t w){return v.t<w;})-q;}
int mark(const Q*q,int u,int j,int side){return side?q[u].b-q[j].a-2:q[j].b-q[u].a-2;}
void features(const Q*q,int n,int u,int j,int side,int hi,int lo,int peak,bool ever,float*z){
 int sg=side?-1:1, v=mark(q,u,j,side), cost=max(10,q[u].a-q[u].b+2);double range=max(1,hi-lo),mid=(q[j].a+q[j].b)*.5;
 z[0]=1;z[1]=(q[j].t-q[u].t)/30000.;z[2]=tanh(v/100.);z[3]=tanh(hi/100.);z[4]=tanh(lo/100.);z[5]=tanh((hi-v)/100.);z[6]=(v-lo)/range;z[7]=(hi-v)/range;z[8]=tanh((q[j].t-q[peak].t)/3000.);z[9]=tanh((q[j].a-q[j].b)/50.);z[10]=tanh((q[j].a-q[j].b-q[u].a+q[u].b)/50.);z[11]=ever;z[12]=tanh((q[j].t-q[j-1].t)/500.);
 int windows[]={250,1000,3000,5000};for(int w=0;w<4;w++){int k=max(0,lower(q,n,q[j].t-windows[w])-1); k=min(k,j);double p=(q[k].a+q[k].b)*.5, high=p,low=p,travel=0,sum=p,prev=p;for(int l=k+1;l<=j;l++){double a=(q[l].a+q[l].b)*.5;high=max(high,a);low=min(low,a);travel+=abs(a-prev);prev=a;sum+=a;}double atr=max(double(cost),high-low);int i=13+w*4;z[i]=tanh(sg*(mid-p)/atr);z[i+1]=sg*(mid-p)/(travel+1);z[i+2]=tanh(sg*(mid-sum/(j-k+1))/atr);z[i+3]=tanh(log1p(atr/cost)/3);}
}
extern "C" void scan(const Q*q,int n,const int*gap,const int*f,const int8_t*s,int N,float*x,int*off,int8_t*g,int*cash,int*oracle,int*terminal){
 for(int i=0;i<N;i++){int u=f[i],side=s[i],hi=mark(q,u,u,side),lo=hi,peak=u;bool ever=false;int k=0;int64_t t=q[u].t;int end=u;while(end+1<n&&q[end+1].t<=t+30000&&gap[end+1]==gap[u])end++;
 int best=NA;for(int j=u+2;j<=end;j++)best=max(best,mark(q,u,j,side));oracle[i]=best;
 int tr=lower(q,n,t+28000);if(tr<n&&tr>u&&q[tr].t<=t+29000)terminal[i]=tr-u;
 for(int j=u+1;j<=end&&k<S;j++){int v=mark(q,u,j,side);if(v>hi){hi=v;peak=j;}lo=min(lo,v);ever|=v>0;int64_t age=q[j].t-t;while(k<S&&age>(k+1)*1000+500)k++;if(k>=S||age<(k+1)*1000)continue;
 int ix=i*S+k;off[ix]=j-u;g[ix]=side*3+(v>0?2:ever?1:0);features(q,n,u,j,side,hi,lo,peak,ever,x+ix*F);
 for(int l=0;l<3;l++){int delay=l==0?0:l==1?250:1000;int e=delay?max(j+1,lower(q,n,q[j].t+delay)):j+1;if(e<=end)cash[ix*3+l]=mark(q,u,e,side);}k++;
 }}
}
extern "C" void exit_features(const Q*q,int n,const int*gap,const int*f,const int8_t*s,const int*e,int N,float*x,int8_t*valid){for(int i=0;i<N;i++){int u=f[i],j=e[i]-1;if(j<=u||e[i]>=n||q[e[i]].t-q[u].t>30000||gap[e[i]]!=gap[u])continue;int hi=mark(q,u,u,s[i]),lo=hi,peak=u;bool ever=false;for(int k=u+1;k<=j;k++){int v=mark(q,u,k,s[i]);if(v>hi){hi=v;peak=k;}lo=min(lo,v);ever|=v>0;}features(q,n,u,j,s[i],hi,lo,peak,ever,x+i*F);valid[i]=1;}}
