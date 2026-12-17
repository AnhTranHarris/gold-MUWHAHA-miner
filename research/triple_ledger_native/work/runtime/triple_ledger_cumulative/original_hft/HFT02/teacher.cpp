#include <algorithm>
#include <cmath>
#include <cstdint>
struct Q{int64_t t;int32_t b,a;};
static double mid(const Q*q,int i){return .5*(q[i].b+q[i].a);}
static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
static int find(const Q*q,int l,int r,int64_t t){return std::lower_bound(q+l,q+r,t,[](const Q&x,int64_t t){return x.t<t;})-q;}
static int end(const Q*q,int n,int f){int j=f;while(j+1<n&&q[j+1].t-q[j].t<=2000&&q[j+1].t<=q[f].t+30000)++j;return j;}
// Five prefix landmarks plus the last observable request before the ledger exit. Retrospective sampling only.
extern "C" void teacher(const Q*q,int n,const int*f,const int8_t*s,const int*r,int N,float*out){
 constexpr int W[]={250,500,1000,2000,5000};
 for(int i=0;i<N;i++){int a=f[i],e=end(q,n,a),x=a+r[i]+1,sg=s[i]?-1:1;if(x<=a+1||x>e)continue;int final=cash(q,a,x,s[i]),peak=-100000,mae=100000;for(int j=a+1;j<=x;j++){peak=std::max(peak,cash(q,a,j,s[i]));mae=std::min(mae,cash(q,a,j,s[i]));}
 for(int k=0;k<6;k++){int j=k==5?x-1:find(q,a+1,x,q[a].t+W[k]);if(j>=x)continue;float*z=out+(i*6+k)*15;int cv=cash(q,a,j,s[i]);z[0]=1;z[1]=final;z[2]=cv;z[3]=peak;z[4]=mae;z[5]=q[j].t-q[a].t;z[6]=q[x].t-q[j].t;int hi=cv,lo=cv;for(int u=a+1;u<=j;u++){hi=std::max(hi,cash(q,a,u,s[i]));lo=std::min(lo,cash(q,a,u,s[i]));}z[7]=hi-cv;z[8]=cv-lo;
 for(int w=0;w<2;w++){int l=j;while(l>0&&q[l].t-q[l-1].t<=2000&&q[l].t-q[j].t>-(w?1000:250))--l;double tr=0;for(int u=l+1;u<=j;u++)tr+=std::abs(mid(q,u)-mid(q,u-1));z[9+2*w]=sg*(mid(q,j)-mid(q,l));z[10+2*w]=z[9+2*w]/std::max(1.,tr);}
 int b=find(q,j+1,e+1,q[j].t+250);z[13]=b<=e?cash(q,a,b,s[i]):NAN;z[14]=q[j].a-q[j].b;
 }} }
