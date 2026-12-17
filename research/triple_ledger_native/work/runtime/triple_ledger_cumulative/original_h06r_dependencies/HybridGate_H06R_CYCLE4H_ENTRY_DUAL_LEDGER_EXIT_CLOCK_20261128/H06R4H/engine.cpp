#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
struct Market{const Q*q;int n;vector<double>sum,travel;vector<int>lo,hi;static constexpr int B=128;Market(const Q*p,int N):q(p),n(N),sum(N+1),travel(N+1),lo((N+B-1)/B,INT32_MAX),hi((N+B-1)/B,INT32_MIN){for(int j=0;j<n;j++){int v=q[j].a+q[j].b;sum[j+1]=sum[j]+v;travel[j+1]=travel[j]+(j?abs(v-q[j-1].a-q[j-1].b):0);lo[j/B]=min(lo[j/B],v);hi[j/B]=max(hi[j/B],v);}}int lower(int64_t t){return lower_bound(q,q+n,t,[](const Q&v,int64_t t){return v.t<t;})-q;}void range(int k,int j,int&l,int&h){l=INT32_MAX;h=INT32_MIN;while(k<=j&&k%B){int x=q[k].a+q[k].b;l=min(l,x);h=max(h,x);k++;}while(k+B-1<=j){l=min(l,lo[k/B]);h=max(h,hi[k/B]);k+=B;}while(k<=j){int x=q[k].a+q[k].b;l=min(l,x);h=max(h,x);k++;}}};
extern "C" void* make(const Q*q,int n){return new Market(q,n);}extern "C" void destroy(void*p){delete (Market*)p;}
extern "C" void feat(void*p,const int*f,const int8_t*s,int N,float*x){auto&m=*(Market*)p;auto q=m.q;int w[]={250,1000,5000,15000,30000,60000,300000,900000};for(int i=0;i<N;i++){int j=f[i],sg=s[i]?-1:1;float*z=x+i*42;int cur=q[j].a+q[j].b;z[0]=tanh((q[j].a-q[j].b)/50.);z[1]=tanh((j?q[j].t-q[j-1].t:0)/500.);for(int h=0;h<8;h++){int k=min(j,m.lower(q[j].t-w[h]));int l,u;m.range(k,j,l,u);double r=max(2,u-l),delta=sg*(cur-q[k].a-q[k].b);int a=2+h*5;z[a]=tanh(delta/r);z[a+1]=delta/(1+m.travel[j+1]-m.travel[k+1]);z[a+2]=tanh(sg*(cur-(m.sum[j+1]-m.sum[k])/(j-k+1))/r);z[a+3]=sg*(2.*(cur-l)/r-1);z[a+4]=tanh(log1p(r/20.)/5.);}}}
extern "C" void peaks(const Q*q,int n,const int*f,int N,int*result){for(int i=0;i<N;i++){int u=f[i],b=-1000000000,a=b,be=-1,ae=-1,j=u+1;bool valid=true;for(;j<n&&q[j].t<=q[u].t+30000;j++){if(q[j].t-q[j-1].t>2000){valid=false;break;}int x=q[j].b-q[u].a-2,y=q[u].b-q[j].a-2;if(x>b){b=x;be=j;}if(y>a){a=y;ae=j;}}valid=valid&&j<n&&j>u+1&&q[j].t-q[j-1].t<=2000;int*z=result+i*5;z[0]=valid;z[1]=b;z[2]=a;z[3]=be;z[4]=ae;}}
